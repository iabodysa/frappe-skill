# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

JS_SUFFIXES = {".js", ".ts", ".vue"}
SKIP_DIRS = {"node_modules", "dist", "build", ".git", "__pycache__", ".claude"}
GENERATED = re.compile(r"(?:\.bundle\.[A-Z0-9]{6,}\.js|\.min\.js|\.map)$")
RULES = ("display", "read_only", "mandatory", "dialog_display", "dialog_read_only", "dialog_mandatory")
PROP_RULE = {"hidden": "display", "read_only": "read_only", "reqd": "mandatory"}
KEY = {"display": "depends_on", "read_only": "read_only_depends_on", "mandatory": "mandatory_depends_on"}
TOGGLE = {"toggle_display": ("hidden", True), "toggle_enable": ("read_only", True), "toggle_reqd": ("reqd", False)}
CALL = re.compile(r"\.\s*(set_df_property|update_docfield_property|toggle_display|toggle_enable|toggle_reqd)\s*\(")
ASSIGN = re.compile(r"\.\s*(hidden|read_only|reqd)\s*=(?![=>])")
WRAP = re.compile(r"\.\s*(hide|show|toggle)\s*\(|\.\s*css\s*\(\s*(?=['\"]display['\"]|\{[^}]*\bdisplay\b)")
DF_TARGET = re.compile(r"(?:^|[^\w$])(?:df|docfield)$|\.df$|get_docfield\s*\(|get_field\s*\(|fields_dict")
FIELD_WRAPPER = re.compile(r"fields_dict|get_field\s*\(|data-fieldname|form-section|section_head|frappe-control")
DIALOG = re.compile(r"(?:^|[.\s(])(?:\w*dialog\w*|\w*dlg\w*|prompt|d)(?:[.\[]|$)", re.IGNORECASE)
FORM_RECEIVER = re.compile(r"(?:^|\.)(?:cur_)?frm(?:$|\.)|\.grid(?:$|\.)")
FORM_ON = re.compile(r"frappe\.ui\.form\.on\s*\(\s*(['\"])([^'\"]+)\1")
CALLBACK = re.compile(r"callback|\.then\s*\(|frappe\.call|xcall|frappe\.db\.get_|async\s|await\s")
TRUTHY = {"1", "true", "!0", "'1'", '"1"'}
FALSY = {"0", "false", "!1", "''", '""', "null", "undefined"}
EVAL_ROOTS = {"doc", "parent", "frappe", "cint", "flt", "cstr", "in_list", "true", "false", "null",
              "undefined", "typeof", "Number", "String", "Boolean", "Math"}


class GateBroken(Exception):
    pass


@dataclass
class Hit:
    file: str
    line: int
    end: int
    rule: str
    via: str
    doctype: str
    field: str
    value: str
    cond: str
    context: str
    suggest: str = ""
    evalable: str = ""
    reason: str = ""


@dataclass
class Source:
    label: str
    text: str
    doctype: str = ""
    added: set[int] | None = None
    hits: list[Hit] = field(default_factory=list)


def squash(text: str | None, limit: int = 160) -> str:
    if text is None:
        return ""
    flat = " ".join(text.split()).replace("|", "\\|")
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def blank(text: str) -> tuple[str, str]:
    clean, skel = list(text), list(text)
    i, n, quote = 0, len(text), None
    while i < n:
        c = text[i]
        if quote:
            if c == "\\" and i + 1 < n:
                if text[i + 1] != "\n":
                    skel[i + 1] = " "
                skel[i] = " "
                i += 2
                continue
            if c == quote or (c == "\n" and quote != "`"):
                quote = None
            elif c != "\n":
                skel[i] = " "
            i += 1
            continue
        if c in "'\"`":
            quote = c
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                clean[k] = skel[k] = " "
            i = j
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if text[k] != "\n":
                    clean[k] = skel[k] = " "
            i = j
            continue
        i += 1
    return "".join(clean), "".join(skel)


def match_back(skel: str, k: int) -> int | None:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = [skel[k]]
    for j in range(k - 1, -1, -1):
        c = skel[j]
        if c in pairs:
            stack.append(c)
        elif c in "([{":
            if pairs[stack[-1]] != c:
                return None
            stack.pop()
            if not stack:
                return j
    return None


def expr_start(skel: str, end: int) -> int:
    i = end
    while i > 0:
        c = skel[i - 1]
        if c in ")]":
            j = match_back(skel, i - 1)
            if j is None:
                break
            i = j
        elif c.isalnum() or c in "_$.":
            i -= 1
        elif c.isspace() and (skel[:i].rstrip().endswith(".") or skel[i - 1:end].lstrip().startswith(".")):
            i -= 1
        else:
            break
    while i < end and skel[i].isspace():
        i += 1
    return i


def call_args(clean: str, skel: str, start: int) -> tuple[list[str], int]:
    args, depth, begin = [], 0, start
    for i in range(start, len(skel)):
        c = skel[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                args.append(clean[begin:i].strip())
                return [a for a in args if a], i
            depth -= 1
        elif c == "," and depth == 0:
            args.append(clean[begin:i].strip())
            begin = i + 1
    return [a for a in args if a], len(skel)


def literal(arg: str) -> str | None:
    m = re.fullmatch(r"\s*(['\"`])([^'\"`]*)\1\s*", arg or "")
    return m.group(2) if m else None


def negate(expr: str) -> str:
    e = expr.strip()
    if e in TRUTHY:
        return "0"
    if e in FALSY:
        return "1"
    m = re.fullmatch(r"!\s*\((.*)\)", e, re.DOTALL)
    if m and match_back(e, len(e) - 1) == e.index("("):
        return m.group(1).strip()
    if e.startswith("!") and not e.startswith("!=") and not re.search(r"[\s&|?:=<>+*/-]", e[1:]):
        return e[1:]
    if re.fullmatch(r"[\w$.]+", e):
        return "!" + e
    return f"!({e})"


def header(clean: str, skel: str, brace: int) -> tuple[str, str]:
    j = brace - 1
    while j >= 0 and skel[j].isspace():
        j -= 1
    if j >= 0 and skel[j] == ")":
        o = match_back(skel, j)
        if o is not None and re.search(r"\bif\s*$", skel[:o]):
            return "if", clean[o + 1:j]
        return "other", clean[max(0, (o or j) - 160):brace]
    if re.search(r"\belse\s*$", skel[: j + 1]):
        k = j - 4
        while k >= 0 and skel[k].isspace():
            k -= 1
        if k >= 0 and skel[k] == "}":
            o = match_back(skel, k)
            if o is not None:
                kind, cond = header(clean, skel, o)
                if kind == "if":
                    return "if", negate(cond)
    return "other", clean[max(0, j - 160):brace]


def inline_if(clean: str, skel: str, pos: int) -> str | None:
    i = pos
    while i > 0:
        c = skel[i - 1]
        if c in ";{}":
            return None
        if c == ")":
            o = match_back(skel, i - 1)
            if o is None:
                return None
            if re.search(r"\bif\s*$", skel[:o]):
                return clean[o + 1:i - 1]
            i = o
            continue
        i -= 1
    return None


def surrounding(clean: str, skel: str, pos: int) -> tuple[str, str]:
    cond = inline_if(clean, skel, pos)
    context, depth, k = "", 0, pos
    for _ in range(16):
        brace = -1
        for j in range(k - 1, -1, -1):
            c = skel[j]
            if c == "}":
                depth += 1
            elif c == "{":
                if depth == 0:
                    brace = j
                    break
                depth -= 1
        if brace < 0:
            break
        kind, text = header(clean, skel, brace)
        if kind == "if" and cond is None and not context:
            cond = text
        elif kind != "if" and CALLBACK.search(text.splitlines()[-1] if text.strip() else text):
            context = "server_callback"
        k, depth = brace, 0
    return squash(cond) if cond is not None else "", context


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def doctype_at(clean: str, pos: int, fallback: str) -> str:
    found = [m.group(2) for m in FORM_ON.finditer(clean, 0, pos)]
    return found[-1] if found else fallback


def rule_for(prop: str, receiver: str) -> str:
    base = PROP_RULE[prop]
    if receiver and not FORM_RECEIVER.search(receiver) and DIALOG.search(receiver):
        return "dialog_" + base
    return base


def field_from(target: str, clean: str, pos: int) -> str:
    m = re.search(r"get_docfield\s*\(\s*[^,]+,\s*(['\"])(\w+)\1", target)
    if m:
        return m.group(2)
    m = re.search(r"get_field\s*\(\s*(['\"])(\w+)\1", target)
    if m:
        return m.group(2)
    m = re.search(r"fields_dict(?:\s*\.\s*(\w+)|\s*\[\s*(['\"])(\w+)\2\s*\])", target)
    if m:
        return m.group(1) or m.group(3)
    m = re.search(r"data-fieldname\s*=\s*\\?['\"]?(\w+)", target)
    if m:
        return m.group(1)
    root = re.match(r"\s*(?:this\.)?([\w$]+)", target)
    if root:
        name = re.escape(root.group(1))
        binds = list(re.finditer(rf"\b{name}\s*=\s*[^;\n]*?get_(doc)?field\s*\(([^)]*)\)", clean[:pos]))
        if binds:
            parts = [p.strip() for p in binds[-1].group(2).split(",")]
            pick = parts[1] if binds[-1].group(1) and len(parts) > 1 else parts[0]
            return literal(pick) or "expr:" + squash(pick, 60)
    return "expr:" + squash(target, 60)


def field_arg(arg: str, before: str = "") -> str:
    lit = literal(arg)
    if lit is not None:
        return lit
    if re.fullmatch(r"[\w$]+", arg.strip()):
        loops = list(re.finditer(rf"\[([^\[\]]*)\]\s*\.\s*forEach\s*\(\s*(?:function\s*)?\(?\s*{re.escape(arg.strip())}\b", before))
        names = re.findall(r"(['\"])(\w+)\1", loops[-1].group(1)) if loops else []
        if names:
            return ",".join(n[1] for n in names)
    items = re.findall(r"(['\"])(\w+)\1", arg)
    if arg.strip().startswith("[") and items:
        return ",".join(i[1] for i in items)
    return "expr:" + squash(arg, 60)


def resolve(prop_on: str, cond: str) -> str:
    v = prop_on.strip()
    if v in TRUTHY:
        return cond or "1"
    if v in FALSY:
        return negate(cond) if cond else "0"
    return f"({cond}) && ({v})" if cond else v


def to_eval(expr: str) -> str:
    out = re.sub(r"\b(?:this\.|me\.|cur_)?frm\.doc\b", "doc", expr)
    return re.sub(r"\b(?:this\.|me\.)?frm\.doc\b", "doc", out)


def is_evalable(expr: str) -> bool:
    bare = re.sub(r"(['\"`])(?:\\.|(?!\1).)*\1", "''", expr)
    roots = re.findall(r"(?<![\w$.])([A-Za-z_$][\w$]*)", bare)
    return all(r in EVAL_ROOTS for r in roots)


def finish(hit: Hit, prop: str, prop_on: str) -> Hit:
    on = resolve(prop_on, hit.cond.replace("\\|", "|"))
    base = hit.rule.replace("dialog_", "")
    if base == "display":
        shown = negate(on)
        if shown in TRUTHY or shown in FALSY:
            hit.suggest = f"hidden={1 if shown in FALSY else 0}"
        else:
            hit.suggest = f"depends_on=eval:{squash(to_eval(shown))}"
            hit.evalable = "yes" if is_evalable(to_eval(shown)) else "no"
        return hit
    if on in TRUTHY or on in FALSY:
        hit.suggest = f"{prop}={1 if on in TRUTHY else 0}"
    else:
        hit.suggest = f"{KEY[base]}=eval:{squash(to_eval(on))}"
        hit.evalable = "yes" if is_evalable(to_eval(on)) else "no"
    return hit


def scan_js(src: Source) -> None:
    clean, skel = blank(src.text)

    def make(pos: int, end: int, rule: str, via: str, fname: str, value: str) -> Hit:
        cond, context = surrounding(clean, skel, pos)
        return Hit(src.label, line_of(clean, pos), line_of(clean, end), rule, via,
                   doctype_at(clean, pos, src.doctype), fname, squash(value), cond, context)

    for m in CALL.finditer(skel):
        verb = m.group(1)
        start = expr_start(skel, m.start())
        receiver = clean[start:m.start()].strip()
        args, close = call_args(clean, skel, m.end())
        if verb in TOGGLE:
            prop, invert = TOGGLE[verb]
            if not args:
                continue
            value = args[1] if len(args) > 1 else "1"
            hit = make(start, close, rule_for(prop, receiver), verb, field_arg(args[0], clean[max(0, start - 800):start]), value)
            src.hits.append(finish(hit, prop, negate(value) if invert else value))
            continue
        if len(args) < 3 or literal(args[1]) not in PROP_RULE:
            continue
        prop = literal(args[1])
        hit = make(start, close, rule_for(prop, receiver), verb, field_arg(args[0], clean[max(0, start - 800):start]), args[2])
        src.hits.append(finish(hit, prop, args[2]))

    for m in ASSIGN.finditer(skel):
        start = expr_start(skel, m.start())
        target = clean[start:m.start()].strip()
        if not target or not DF_TARGET.search(target):
            continue
        stop = re.search(r"[;\n]", skel[m.end():])
        end = m.end() + (stop.start() if stop else len(skel) - m.end())
        value = clean[m.end():end].strip()
        prop = m.group(1)
        hit = make(start, end, rule_for(prop, target), "df_assign", field_from(target, clean, start), value)
        src.hits.append(finish(hit, prop, value))

    for m in WRAP.finditer(skel):
        start = expr_start(skel, m.start())
        target = clean[start:m.start()]
        if not FIELD_WRAPPER.search(target):
            continue
        found = re.search(r"\.\s*find\s*\(([^)]*)\)", target)
        if found and not FIELD_WRAPPER.search(found.group(1)):
            continue
        args, close = call_args(clean, skel, m.end())
        verb = m.group(1) or "css"
        if verb == "hide":
            hidden_on = "1"
        elif verb == "show":
            hidden_on = "0"
        elif verb == "toggle":
            hidden_on = negate(args[0]) if args else "toggle()"
        else:
            hidden_on = "1" if "none" in " ".join(args) else "0"
        hit = make(start, close, rule_for("hidden", target), f"wrapper_{verb}", field_from(target, clean, start),
                   " ".join(args) or verb)
        src.hits.append(finish(hit, "hidden", hidden_on))


PY_ASSIGN = re.compile(r"([\w.]+(?:\([^()\n]*\))?(?:\.[\w]+)*)\.(hidden|read_only|reqd)\s*=(?!=)")
PY_SET = re.compile(r"([\w.]+(?:\([^()\n]*\))?)\.set\(\s*(['\"])(hidden|read_only|reqd)\2\s*,\s*([^)\n]*)\)")


def py_cond(lines: list[str], idx: int) -> str:
    indent = len(lines[idx]) - len(lines[idx].lstrip())
    for j in range(idx - 1, -1, -1):
        row = lines[j]
        if not row.strip():
            continue
        lead = len(row) - len(row.lstrip())
        if lead < indent:
            m = re.match(r"\s*(?:if|elif)\s+(.*):\s*$", row)
            return squash(m.group(1)) if m else ""
    return ""


def scan_py(src: Source) -> None:
    lines = [re.sub(r"#.*$", "", row) for row in src.text.splitlines()]
    flat = "\n".join(lines)
    for idx, row in enumerate(lines):
        found = [(m.group(1), m.group(2), row[m.end():].strip(), m.start()) for m in PY_ASSIGN.finditer(row)]
        found += [(m.group(1), m.group(3), m.group(4).strip(), m.start()) for m in PY_SET.finditer(row)]
        for target, prop, value, col in found:
            if not DF_TARGET.search(target) and not re.search(r"(?:^|\.)(?:field|f)$", target):
                continue
            pos = sum(len(r) + 1 for r in lines[:idx]) + col
            meta = re.search(r"get_meta\(\s*(['\"])([^'\"]+)\1", row)
            hit = Hit(src.label, idx + 1, idx + 1, PROP_RULE[prop], "py_df_mutation",
                      meta.group(2) if meta else src.doctype, field_from(target, flat, pos),
                      squash(value), py_cond(lines, idx), "")
            src.hits.append(finish(hit, prop, value))


def scan_source(src: Source) -> None:
    if src.label.endswith(".py"):
        scan_py(src)
    else:
        scan_js(src)
    if src.added is not None:
        src.hits = [h for h in src.hits if src.added.intersection(range(h.line, h.end + 1))]


def packages(root: Path) -> list[Path]:
    if (root / "hooks.py").is_file():
        return [root]
    return sorted(p.parent for p in root.glob("*/hooks.py") if not p.parent.name.startswith("."))


def app_files(pkg: Path) -> list[Path]:
    out = []
    for dirpath, dirnames, filenames in os.walk(pkg):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if GENERATED.search(name):
                continue
            if path.suffix in JS_SUFFIXES or path.suffix == ".py":
                out.append(path)
    return out


def added_lines(root: Path, base: str) -> dict[str, set[int]]:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True, env=env)
    if top.returncode:
        raise GateBroken(f"--base needs a git repository at {root}")
    diff = subprocess.run(["git", "-C", str(root), "diff", "-U0", "--no-color", "--no-ext-diff", base, "--", "."],
                          capture_output=True, text=True, env=env)
    if diff.returncode:
        raise GateBroken(f"git diff {base}: {diff.stderr.strip().splitlines()[-1:] or diff.returncode}")
    out: dict[str, set[int]] = {}
    current = None
    for row in diff.stdout.splitlines():
        if row.startswith("+++ "):
            current = None if row[4:] == "/dev/null" else str((Path(top.stdout.strip()) / row[6:]).resolve())
            if current:
                out.setdefault(current, set())
        elif row.startswith("@@") and current:
            m = re.search(r"\+(\d+)(?:,(\d+))?", row)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            out[current].update(range(start, start + count))
    return out


def read_site_scripts(path: str) -> list[Source]:
    out = []
    try:
        rows = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise GateBroken(f"site scripts {path}: {exc.strerror}") from exc
    for n, row in enumerate(rows, 1):
        if not row.strip():
            continue
        try:
            obj = json.loads(row)
        except json.JSONDecodeError as exc:
            raise GateBroken(f"site scripts {path}:{n}: {exc.msg}") from exc
        if not isinstance(obj.get("script"), str):
            raise GateBroken(f"site scripts {path}:{n}: no script")
        out.append(Source(f"client_script:{obj.get('name', n)}", obj["script"], str(obj.get("dt") or "")))
    return out


def default_whitelist() -> str:
    base = os.environ.get("UI_RULES_DATA") or str(Path.home() / ".claude" / "data" / "ui-rules")
    return str(Path(base) / "whitelist.tsv")


def read_whitelist(path: str) -> tuple[dict[tuple[str, str, str], str], list[str]]:
    allowed, refused = {}, []
    if not Path(path).is_file():
        return allowed, refused
    for n, row in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not row.strip() or (n == 1 and row.startswith("file\t")):
            continue
        cols = [c.strip() for c in row.split("\t")]
        if len(cols) != 4:
            refused.append(f"{n}|reason:need 4 tab columns file,rule,fieldname,reason")
        elif not cols[3]:
            refused.append(f"{n}|reason:no reason")
        elif not all(cols[:3]) or any(ch in "".join(cols[:3]) for ch in "*?"):
            refused.append(f"{n}|reason:wildcard or empty key")
        elif cols[1] not in RULES:
            refused.append(f"{n}|reason:unknown rule {cols[1]}")
        else:
            allowed[(cols[0], cols[1], cols[2])] = cols[3]
    return allowed, refused


CONTROL_JS = """frappe.ui.form.on("Demo Order", {
  refresh(frm) {
    frm.toggle_display("note", frm.doc.status === "Open");
    if (frm.doc.docstatus === 1) {
      frm.set_df_property("amount", "read_only", 1);
    }
    frm.toggle_reqd("reason", frm.doc.status === "Lost");
    frm.fields_dict.items.grid.update_docfield_property("rate", "hidden", frm.doc.is_free);
    frappe.meta.get_docfield("Demo Order Item", "qty", frm.doc.name).reqd = 1;
    frm.fields_dict.terms.$wrapper.hide();
    frm.toggle_enable("customer", frm.doc.__islocal);
    let d = new frappe.ui.Dialog({fields: []});
    d.set_df_property("bank", "hidden", 1);
    d.set_df_property("iban", "read_only", 1);
    d.set_df_property("swift", "reqd", 1);
    frm.dashboard.hide();
    block.hidden = true;
    // frm.toggle_display("commented", 0);
    frm.set_df_property("amount", "description", "x");
  }
});
"""
CONTROL_PY = """def setup(meta):
    df = meta.get_field("total")
    df.read_only = 1
"""
CONTROL_EXPECT = {
    ("display", "toggle_display", "note"), ("read_only", "set_df_property", "amount"),
    ("mandatory", "toggle_reqd", "reason"), ("display", "update_docfield_property", "rate"),
    ("mandatory", "df_assign", "qty"), ("display", "wrapper_hide", "terms"),
    ("read_only", "toggle_enable", "customer"), ("dialog_display", "set_df_property", "bank"),
    ("dialog_read_only", "set_df_property", "iban"), ("dialog_mandatory", "set_df_property", "swift"),
    ("read_only", "py_df_mutation", "total"),
}
CONTROL_SHAPE = {("read_only", "amount"): ("Demo Order", "read_only_depends_on=eval:doc.docstatus === 1")}


def control() -> tuple[int, int, list[str]]:
    js, py = Source("control.js", CONTROL_JS), Source("control.py", CONTROL_PY)
    scan_source(js)
    scan_source(py)
    got = {(h.rule, h.via, h.field): h for h in js.hits + py.hits}
    missed = [f"{r}/{v}/{f}" for r, v, f in sorted(CONTROL_EXPECT - set(got))]
    extra = [f"false_positive:{h.line}" for k, h in got.items() if k not in CONTROL_EXPECT]
    for (rule, fname), (dt, suggest) in CONTROL_SHAPE.items():
        hit = next((h for h in got.values() if h.rule == rule and h.field == fname), None)
        if hit is None or hit.doctype != dt or hit.suggest != suggest:
            missed.append(f"shape:{rule}/{fname}")
    total = len(CONTROL_EXPECT) + len(CONTROL_SHAPE) + 1
    caught = total - len(missed) - (1 if extra else 0)
    return caught, total, missed + extra


def render(hit: Hit, tag: str) -> str:
    parts = [f"{tag}:{hit.file}:{hit.line}", f"rule:{hit.rule}", f"via:{hit.via}", f"doctype:{hit.doctype or '-'}",
             f"field:{hit.field}", f"value:{hit.value or '-'}", f"if:{hit.cond or '-'}",
             f"suggest:{hit.suggest}"]
    if hit.evalable:
        parts.append(f"evalable:{hit.evalable}")
    if hit.context:
        parts.append(f"context:{hit.context}")
    if hit.reason:
        parts.append(f"reason:{hit.reason}")
    return " | ".join(parts)


def run(args: argparse.Namespace) -> int:
    caught, total, missed = control()
    if missed:
        print(f"control:{caught}/{total} | missed:{','.join(missed)}")
        print("verdict:BROKEN | reason:control missed")
        return 2
    root = Path(args.root).resolve()
    try:
        added = added_lines(root, args.base) if args.base else None
        sources = []
        for pkg in packages(root):
            for path in app_files(pkg):
                key = str(path.resolve())
                if added is not None and key not in added:
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                sources.append(Source(str(path.relative_to(root)), text, "", added.get(key) if added is not None else None))
        files = len(sources)
        if args.site_scripts:
            sources += read_site_scripts(args.site_scripts)
    except GateBroken as exc:
        print(f"control:{caught}/{total}")
        print(f"verdict:BROKEN | reason:{exc}")
        return 2
    allowed, refused = read_whitelist(args.whitelist)
    blocked, passed = [], []
    for src in sources:
        scan_source(src)
        for hit in src.hits:
            reason = allowed.get((hit.file, hit.rule, hit.field))
            if reason:
                hit.reason = reason
                passed.append(hit)
            else:
                blocked.append(hit)
    by_rule = {r: sum(1 for h in blocked if h.rule == r) for r in RULES}
    py = sum(1 for src in sources[:files] if src.label.endswith(".py"))
    print(f"consumed:{files} | js_ts_vue:{files - py} | py:{py} | site_scripts:{len(sources) - files} | scope:{'since ' + args.base if args.base else 'whole app'}"
          f" | control:{caught}/{total} | hits:{len(blocked)} | allowed:{len(passed)}")
    print("by_rule:" + ",".join(f"{r}={n}" for r, n in by_rule.items()))
    for hit in blocked:
        print(render(hit, "hit"))
    for hit in passed:
        print(render(hit, "allowed"))
    for row in refused:
        print(f"whitelist_refused:{row}")
    if refused:
        print("verdict:BROKEN | reason:whitelist row refused")
        return 2
    if not sources and not args.base:
        print("verdict:BROKEN | reason:zero files consumed")
        return 2
    print(f"verdict:{'BLOCK' if blocked else 'PASS'} | unallowed:{len(blocked)}")
    return 1 if blocked else 0


def add_arguments(sub) -> None:
    parser = sub.add_parser("ui-rules", help="Block a field shown, locked or required by hand in JS or Python instead of depends_on, read_only_depends_on or mandatory_depends_on")
    parser.add_argument("--root", default=".", help="App repository or app package directory")
    parser.add_argument("--base", default=None, help="Judge only lines added since this git ref")
    parser.add_argument("--site-scripts", default=None, help="JSONL rows name,dt,script of Client Scripts read from a site")
    parser.add_argument("--whitelist", default=default_whitelist(), help="TSV file,rule,fieldname,reason; a row with no reason is refused")
