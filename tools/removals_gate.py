# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import PurePosixPath

LAYOUT = {"Section Break", "Column Break", "Tab Break"}
LIST_FLAGS = ("in_list_view", "in_grid_view")
HOOK_KEYS = {"scheduler_events", "doc_events", "fixtures", "after_migrate", "before_migrate",
             "extend_doctype_class", "jinja"}
EVIDENCE = re.compile(r"^(?:[A-Z_]+\|)?removal:(?P<id>.+?)\s*\|\s*consumer_check:(?P<check>.*?)\s*\|\s*result:(?P<result>.+?)\s*$")
PROD = re.compile(r"\bprod", re.IGNORECASE)


class GateBroken(Exception):
    pass


@dataclass
class Facts:
    present: dict[str, tuple[str, str]] = field(default_factory=dict)
    imposed: dict[str, tuple[str, str]] = field(default_factory=dict)
    layout: set[str] = field(default_factory=set)
    unparsed: dict[str, str] = field(default_factory=dict)

    def keep(self, rid: str, kind: str, parent: str = "") -> None:
        self.present[rid.replace("|", "/")] = (kind, parent)

    def impose(self, rid: str, kind: str, parent: str = "") -> None:
        self.imposed[rid.replace("|", "/")] = (kind, parent)


def _flag(value) -> bool:
    return str(value).strip() in {"1", "True", "true"}


def _field_facts(facts: Facts, dt: str, row: dict, kind: str, parent: str) -> None:
    name = row.get("fieldname")
    if not name:
        return
    if row.get("fieldtype") in LAYOUT:
        facts.layout.add(f"{dt}.{name}")
        return
    own = f"{kind}:{dt}.{name}"
    facts.keep(own, kind, parent)
    for flag in LIST_FLAGS:
        if _flag(row.get(flag, 0)):
            facts.keep(f"list_column:{dt}.{name}.{flag}", "list_column", own)
    if kind == "custom_field" and not _flag(row.get("hidden", 0)):
        facts.keep(f"hidden:{dt}.{name}", "hidden", own)


def _property_setter(facts: Facts, row: dict) -> None:
    dt = row.get("doc_type") or ""
    target = row.get("field_name") or row.get("row_name") or "(doctype)"
    prop = row.get("property") or ""
    own = f"property_setter:{dt}.{target}.{prop}"
    facts.keep(own, "property_setter")
    if prop in LIST_FLAGS:
        if _flag(row.get("value")):
            facts.keep(f"list_column:{dt}.{target}.{prop}", "list_column", own)
        else:
            facts.impose(f"list_column:{dt}.{target}.{prop}", "list_column")
    if prop == "hidden" and _flag(row.get("value")):
        facts.impose(f"hidden:{dt}.{target}", "hidden")


def _record(facts: Facts, row: dict) -> None:
    doctype = row.get("doctype")
    if doctype == "Custom Field":
        _field_facts(facts, row.get("dt") or "", row, "custom_field", "")
    elif doctype == "Property Setter":
        _property_setter(facts, row)
    elif doctype == "DocType" and isinstance(row.get("fields"), list):
        name = row.get("name") or ""
        facts.keep(f"doctype:{name}", "doctype")
        kind = "settings_field" if _flag(row.get("issingle", 0)) else "field"
        for column in row["fields"]:
            if isinstance(column, dict):
                _field_facts(facts, name, column, kind, f"doctype:{name}")
    elif doctype and row.get("name"):
        facts.keep(f"record:{doctype}:{row['name']}", "record")


def json_facts(facts: Facts, text: str, path: str) -> None:
    try:
        data = json.loads(text)
    except ValueError:
        facts.unparsed[f"unparsed:{path}"] = path
        return
    if isinstance(data, list):
        for row in data:
            if isinstance(row, dict):
                _record(facts, row)
        return
    if not isinstance(data, dict):
        return
    if "custom_fields" in data or "property_setters" in data:
        for row in data.get("custom_fields") or []:
            _field_facts(facts, row.get("dt") or data.get("doctype") or "", row, "custom_field", "")
        for row in data.get("property_setters") or []:
            _property_setter(facts, row)
        return
    _record(facts, data)


def _is_whitelist(node: ast.expr) -> bool:
    target = node.func if isinstance(node, ast.Call) else node
    return (isinstance(target, ast.Name) and target.id == "whitelist") or (
        isinstance(target, ast.Attribute) and target.attr == "whitelist")


def _fixture_leaves(item) -> list[str]:
    if not isinstance(item, dict):
        return [f"fixtures/{item}"]
    dt = item.get("dt") or item.get("doctype") or "?"
    leaves = [f"fixtures/{dt}"]
    filters = item.get("filters") or []
    if isinstance(filters, dict):
        filters = [[key, *(value if isinstance(value, (list, tuple)) else ["=", value])]
                   for key, value in filters.items()]
    for row in filters:
        if isinstance(row, (list, tuple)) and len(row) == 3 and isinstance(row[2], (list, tuple)):
            leaves += [f"fixtures/{dt}/{row[0]} {row[1]}/{value}" for value in row[2]]
        else:
            leaves.append(f"fixtures/{dt}/{json.dumps(row, sort_keys=True, ensure_ascii=False)}")
    return leaves


def _hook_leaves(path: list[str], value) -> list[str]:
    if isinstance(value, dict):
        return [leaf for key, inner in value.items() for leaf in _hook_leaves([*path, str(key)], inner)]
    if isinstance(value, (list, tuple)):
        return [leaf for inner in value for leaf in _hook_leaves(path, inner)]
    return ["/".join([*path, str(value)])]


def hook_facts(facts: Facts, tree: ast.Module) -> None:
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AugAssign):
            target, value = node.target, node.value
        else:
            continue
        if not isinstance(target, ast.Name):
            continue
        key = target.id
        if key not in HOOK_KEYS and not key.startswith("override_"):
            continue
        try:
            literal = ast.literal_eval(value)
        except (ValueError, TypeError, SyntaxError, RecursionError):
            digest = hashlib.sha1(ast.dump(value).encode()).hexdigest()[:10]
            facts.keep(f"hook:{key}/unparsed-{digest}", "hook")
            continue
        if key == "fixtures":
            leaves = [leaf for item in literal for leaf in _fixture_leaves(item)]
        else:
            leaves = _hook_leaves([key], literal)
        for leaf in leaves:
            facts.keep(f"hook:{leaf}", "hook")


def py_facts(facts: Facts, text: str, path: str, module: str) -> None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        facts.unparsed[f"unparsed:{path}"] = path
        return
    if PurePosixPath(path).name == "hooks.py":
        hook_facts(facts, tree)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(_is_whitelist(d) for d in node.decorator_list):
                facts.keep(f"whitelisted:{module}.{node.name}", "whitelisted")
        elif isinstance(node, ast.ClassDef):
            for inner in node.body:
                if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
                        _is_whitelist(d) for d in inner.decorator_list):
                    facts.keep(f"whitelisted:{module}.{node.name}.{inner.name}", "whitelisted")


def diff_facts(base: Facts, head: Facts) -> dict[str, tuple[str, str]]:
    removed = {rid: kind for rid, kind in base.present.items() if rid not in head.present}
    removed.update({rid: kind for rid, kind in head.imposed.items() if rid not in base.imposed})
    removed.update({rid: ("unparsed", "") for rid in {**base.unparsed, **head.unparsed}})
    return {rid: (kind, parent) for rid, (kind, parent) in removed.items() if parent not in removed}


def _git(repo: str, *args: str) -> str:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    run = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=env)
    if run.returncode:
        tail = run.stderr.strip().splitlines()
        raise GateBroken(f"git {' '.join(args[:2])}: {tail[-1] if tail else run.returncode}")
    return run.stdout


def _blob(repo: str, ref: str, path: str) -> str | None:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    run = subprocess.run(["git", "-C", repo, "show", f"{ref}:{path}"], capture_output=True, env=env)
    return run.stdout.decode("utf-8", "replace") if run.returncode == 0 else None


def _changes(repo: str, base: str, head: str) -> list[tuple[str, str | None, str | None]]:
    tokens = _git(repo, "diff", "--name-status", "-M", "-z", base, head).split("\0")
    out, i = [], 0
    while i < len(tokens) and tokens[i]:
        status = tokens[i][0]
        if status in "RC":
            out.append((status, tokens[i + 1], tokens[i + 2]))
            i += 3
        else:
            path = tokens[i + 1]
            out.append((status, None if status == "A" else path, None if status == "D" else path))
            i += 2
    return out


def _package_roots(repo: str, *refs: str) -> list[str]:
    roots = set()
    for ref in refs:
        for path in _git(repo, "ls-tree", "-r", "--name-only", ref).splitlines():
            if PurePosixPath(path).name == "hooks.py":
                roots.add(str(PurePosixPath(path).parent))
    return sorted(roots, key=len, reverse=True)


def _module(path: str, roots: list[str]) -> str:
    pure = PurePosixPath(path)
    for root in roots:
        if root != "." and pure.is_relative_to(root):
            pure = pure.relative_to(PurePosixPath(root).parent)
            break
    parts = list(pure.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _read(facts: Facts, text: str | None, path: str, roots: list[str]) -> int:
    if text is None:
        return 0
    if path.endswith(".json"):
        json_facts(facts, text, path)
        return 1
    if path.endswith(".py"):
        py_facts(facts, text, path, _module(path, roots))
        return 1
    return 0


def scan(repo: str, base: str, head: str) -> tuple[dict[str, tuple[str, str]], dict[str, str], set[str], int]:
    changes = _changes(repo, base, head)
    roots = _package_roots(repo, base, head)
    before, after, sources, read = Facts(), Facts(), {}, 0
    for status, old, new in changes:
        if old:
            read += _read(before, _blob(repo, base, old), old, roots)
        if new:
            read += _read(after, _blob(repo, head, new), new, roots)
        if status == "D" and old and "fixtures" in PurePosixPath(old).parts:
            before.keep(f"fixture_file:{old}", "fixture_file")
        for rid in set(before.present) | set(after.imposed) | set(before.unparsed) | set(after.unparsed):
            sources.setdefault(rid, old or new or "")
    removed = diff_facts(before, after)
    layout = before.layout - after.layout
    return removed, sources, layout, read


CONTROL_BASE = {
    "demo/demo/doctype/demo_settings/demo_settings.json": json.dumps({
        "doctype": "DocType", "name": "Demo Settings", "issingle": 1,
        "fields": [{"fieldname": "enabled", "fieldtype": "Check"}]}),
    "demo/demo/custom/payroll_entry.json": json.dumps({"doctype": "Payroll Entry", "property_setters": []}),
    "demo/hooks.py": 'scheduler_events = {"cron": {"* * * * *": ["demo.api.tick"]}}\n',
    "demo/api.py": "import frappe\n\n@frappe.whitelist()\ndef download():\n\treturn 1\n",
}
CONTROL_HEAD = {
    "demo/demo/doctype/demo_settings/demo_settings.json": json.dumps({
        "doctype": "DocType", "name": "Demo Settings", "issingle": 1, "fields": []}),
    "demo/demo/custom/payroll_entry.json": json.dumps({"doctype": "Payroll Entry", "property_setters": [
        {"doctype": "Property Setter", "doc_type": "Payroll Entry", "field_name": "branch",
         "property": "hidden", "value": "1"}]}),
    "demo/hooks.py": "scheduler_events = {}\n",
    "demo/api.py": "import frappe\n",
}
CONTROL_EXPECT = {"settings_field:Demo Settings.enabled", "hidden:Payroll Entry.branch",
                  "hook:scheduler_events/cron/* * * * */demo.api.tick", "whitelisted:demo.api.download"}


def control() -> set[str]:
    before, after = Facts(), Facts()
    for path, text in CONTROL_BASE.items():
        _read(before, text, path, ["demo"])
    for path, text in CONTROL_HEAD.items():
        _read(after, text, path, ["demo"])
    return CONTROL_EXPECT - set(diff_facts(before, after))


def read_evidence(path: str | None) -> dict[str, tuple[str, str]]:
    if not path:
        return {}
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError as exc:
        raise GateBroken(f"evidence {path}: {exc.strerror}") from exc
    found = {}
    for line in lines:
        match = EVIDENCE.match(line.strip())
        if match:
            found[match["id"].strip()] = (match["check"].strip(), match["result"].strip())
    return found


def judge(rid: str, kind: str, evidence: dict[str, tuple[str, str]]) -> str:
    if rid not in evidence:
        return "missing"
    check, result = evidence[rid]
    if not PROD.search(check):
        return "consumer_check_not_prod"
    if result == "none":
        return "ok"
    if result.startswith("unaffected:"):
        return "ok" if kind == "hidden" else f"unaffected_needs_hidden:{kind}"
    if result.startswith("found:"):
        return result
    return f"bad_result:{result}"


def run(args: argparse.Namespace) -> int:
    try:
        missed = control()
        if missed:
            raise GateBroken(f"control missed {','.join(sorted(missed))}")
        repo = _git(args.root, "rev-parse", "--show-toplevel").strip()
        base = _git(repo, "rev-parse", "--short", f"{args.base}^{{commit}}").strip()
        head = _git(repo, "rev-parse", "--short", f"{args.head}^{{commit}}").strip()
        removed, sources, layout, read = scan(repo, base, head)
        evidence = read_evidence(args.evidence)
    except GateBroken as exc:
        print(f"verdict:FAIL | error:{exc}")
        return 3
    states = {rid: judge(rid, removed[rid][0], evidence) for rid in removed}
    blocked = sorted(rid for rid, state in states.items() if state != "ok")
    print(f"removals:{len(removed)} | base:{base} | head:{head} | files_parsed:{read}"
          f" | control:{len(CONTROL_EXPECT)}/{len(CONTROL_EXPECT)}")
    for rid in blocked + sorted(rid for rid in removed if rid not in blocked):
        print(f"removal:{rid} | class:{removed[rid][0]} | path:{sources.get(rid, '')} | evidence:{states[rid]}")
    if layout:
        print(f"layout_skipped:{len(layout)} | ids:{','.join(sorted(layout))}")
    for rid in sorted(set(evidence) - set(removed)):
        print(f"evidence_unused:{rid}")
    print(f"verdict:{'BLOCK' if blocked else 'PASS'} | unmatched:{len(blocked)}")
    return 2 if blocked else 0


def add_arguments(sub) -> None:
    parser = sub.add_parser("removals", help="Block a release while a removal since --base lacks a prod consumer read in the evidence file")
    parser.add_argument("--root", default=".", help="App git repository")
    parser.add_argument("--base", required=True, help="Commit of the last released version")
    parser.add_argument("--head", default="HEAD", help="Commit the release carries (default HEAD)")
    parser.add_argument("--evidence", default=None,
                        help="Lines: removal:<id> | consumer_check:<where read on prod> | result:none|found:<what>|unaffected:<why> (hidden class only: the stored value stays)")
