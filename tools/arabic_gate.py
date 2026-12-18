# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import bisect
import csv
import fnmatch
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_translations import _CALL_START, _NEXT_LITERAL, clean_text
from ctlkit.config import discover_config

WORKTREE = "WORKTREE"
LETTER = "\u0621-\u064a"
ARABIC = re.compile(f"[{LETTER}]")
WORD = re.compile(f"[{LETTER}\u064b-\u0652]+")
HARAKAT = re.compile("[\u064b-\u0652]")
LITERAL_EXT = {".json", ".js", ".vue", ".html", ".py"}
QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|`([^`]*)`')
TAG = re.compile(r"<[^<>]+>")
BREAK_TAG = re.compile(r"<\s*(?:br|/p|/li|/div|/h[1-6])\s*/?>", re.I)
ENTITY = re.compile(r"&\w+;")
PLACEHOLDER = re.compile(r"\{[^{}]*\}|%\([^)]*\)[sd]|%[sd]|<[^<>]+>")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
URL = re.compile(r"https?://\S+")
LATIN = re.compile(r"[A-Za-z][A-Za-z0-9]+")
SENTENCE_START = re.compile(f"(?:^|[.\u061f!:\\n]\\s*)(\u0648[{LETTER}\u064b-\u0652]+)")
DEFINITE = ("\u0627\u0644", "\u0628\u0627\u0644", "\u0648\u0627\u0644", "\u0644\u0644", "\u0641\u0627\u0644", "\u0643\u0627\u0644")
KAF, KAF_MIM, ALEF_KAF = "\u0643", "\u0643\u0645", "\u0627\u0643"
CONJ = ("\u0648", "\u0641")
JUDGE_VERDICTS = ("native", "literal", "wrong-meaning", "untrue-claim")

SHORT_VOWEL = re.compile("[\u064c-\u0650\u0652]")
ADVERBIAL = re.compile(f"(?:\u0627\u064b|\u064b\u0627|\u0621\u064b)(?![{LETTER}])")
INDIC_DIGIT = re.compile("[\u0660-\u0669\u06f0-\u06f9]")
LABEL = re.compile(r"[A-Z][A-Za-z()]*(?: [A-Za-z()]+){0,4}")
DATE_LABEL = re.compile(r"(?:[A-Z][\w()]* ){0,4}Date")
TERMINAL = {".": ".", "?": "\u061f", "!": "!", ":": ":"}
CLOSERS = ".\u061f!?"
R_RULES = ("R03", "R04", "R10", "R11", "R22", "R23", "R24", "R25", "R26", "R27", "R30")
CONTEXT_KW = re.compile(r"\s*context\s*=\s*(['\"])((?:\\.|(?!\1).)*)\1\s*$", re.S)
LITERAL_ARG = re.compile(r"\s*(['\"])((?:\\.|(?!\1).)*)\1\s*$", re.S)
KEYWORD_ARG = re.compile(r"\s*[A-Za-z_]\w*\s*=(?!=)")
CALL_WINDOW = 2000
OWNER_WHITELIST = "whitelist-owner.tsv"
REGISTER = "saudi-register.tsv"
REGISTER_GROUND = ("hard", "yes")
REGISTER_ATTACH = 3


class GateError(Exception):
    pass


@dataclass
class Item:
    kind: str
    path: str
    line: int
    source: str
    value: str
    context: str
    base_value: str | None = None
    via: str = ""
    where: tuple[str, ...] = ()


def read_tsv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return [{k: (v or "") for k, v in row.items()} for row in csv.DictReader(f, delimiter="\t")]


def load_patterns(path: Path) -> dict:
    cfg: dict = {"regex": {}, "pronoun": [], "kaf_exempt": set(), "rootword": set(), "prefix": [],
                 "function": set(), "allow": set(), "question": None, "scope": None, "conjunction_source": None}
    for row in read_tsv(path):
        rule, kind, value = row["rule"], row["kind"], row["value"]
        if kind == "regex":
            cfg["regex"][rule] = re.compile(value)
        elif kind in ("question", "scope", "conjunction_source"):
            cfg[kind] = re.compile(value)
        elif kind == "pronoun":
            cfg["pronoun"].append(re.compile(f"(?<![{LETTER}]){re.escape(value)}(?![{LETTER}])"))
        elif kind == "prefix":
            cfg["prefix"].append(value)
        elif kind in cfg:
            cfg[kind].add(value)
        else:
            raise GateError(f"patterns_unknown_kind:{kind}|file:{path}")
    for key in ("question", "scope", "conjunction_source"):
        if cfg[key] is None:
            raise GateError(f"patterns_missing_kind:{key}|file:{path}")
    return cfg


def whitelist_rows(rows: list[dict], origin: str) -> list[dict]:
    entries = []
    for row in rows:
        if not row["reason"].strip():
            raise GateError(f"whitelist_entry_without_reason:{row['rule']}|{row['match'][:60]}|file:{origin}")
        if row["match_kind"] not in ("value", "contains", "source", "path", "verbatim_file"):
            raise GateError(f"whitelist_unknown_match_kind:{row['match_kind']}|file:{origin}")
        if row["match_kind"] == "verbatim_file":
            lines = Path(row["match"]).read_text(encoding="utf-8").splitlines()
            row["phrases"] = [l.strip().rstrip(".") for l in lines
                              if ARABIC.search(l) and not l.startswith(("q-", "fmt")) and len(l.strip()) >= 8]
        entries.append(row)
    return entries


def load_whitelist(paths: list[Path]) -> list[dict]:
    return [e for path in paths for e in whitelist_rows(read_tsv(path), str(path))]


def whitelisted(item: Item, rule: str, entries: list[dict]) -> bool:
    for e in entries:
        if e["rule"] not in ("*", rule):
            continue
        kind, match = e["match_kind"], e["match"]
        if kind == "value" and item.value == match:
            return True
        if kind == "contains" and match in item.value:
            return True
        if kind == "source" and item.source == match:
            return True
        if kind == "path" and fnmatch.fnmatch(item.path, match):
            return True
        if kind == "verbatim_file" and any(p in item.value for p in e["phrases"]):
            return True
    return False


def plain(value: str) -> str:
    return TAG.sub(" ", BREAK_TAG.sub("\n", value))


def waw_open(source: str, text: str, cfg: dict) -> bool:
    for m in SENTENCE_START.finditer(text):
        word = HARAKAT.sub("", m.group(1))
        if not text[: m.start(1)].strip() and cfg["conjunction_source"].search(source):
            continue
        if word in cfg["rootword"] or m.group(1) in cfg["rootword"]:
            continue
        rest = word[1:]
        if rest in cfg["function"] or (len(rest) >= 2 and rest.startswith(tuple(cfg["prefix"]))):
            return True
    return False


def kaf_suffixed(word: str, cfg: dict) -> bool:
    if len(word) < 4 or word in cfg["kaf_exempt"] or word.startswith(DEFINITE) or word.endswith(ALEF_KAF):
        return False
    return word.endswith(KAF) or word.endswith(KAF_MIM)


def second_person(source: str, text: str, context: str, path: str, cfg: dict) -> bool:
    if not cfg["scope"].search(" ".join((context, path, source))):
        return False
    if cfg["question"].search(text) or any(p.search(text) for p in cfg["pronoun"]):
        return True
    for raw in WORD.findall(text):
        word = HARAKAT.sub("", raw)
        if word[:1] in CONJ and (word[1:] in cfg["kaf_exempt"] or not kaf_suffixed(word[1:], cfg)):
            continue
        if kaf_suffixed(word, cfg):
            return True
    return False


def untranslated(source: str, value: str, allow: set[str]) -> bool:
    stripped = PLACEHOLDER.sub(" ", URL.sub(" ", EMAIL.sub(" ", ENTITY.sub(" ", value))))
    return any(t not in allow for t in LATIN.findall(stripped))


def p_rules(item: Item, cfg: dict) -> set[str]:
    text = plain(item.value)
    hits = {rule for rule, rx in cfg["regex"].items() if rx.search(text)}
    if waw_open(item.source, text, cfg):
        hits.add("waw_open")
    if second_person(item.source, text, item.context, item.path, cfg):
        hits.add("second_person")
    if item.kind == "untrimmed":
        return {"untrimmed_source"}
    if item.kind == "csv" and item.value.strip() and untranslated(item.source, item.value, cfg["allow"]):
        hits.add("untranslated_en")
    return hits


def load_register(directory: Path | None) -> list[dict[str, str]]:
    if directory is None or not (directory / REGISTER).is_file():
        return []
    lines = [l for l in (directory / REGISTER).read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith(("fmt:", "@source"))]
    rows = list(csv.DictReader(lines, delimiter="\t"))
    return [{k: (v or "") for k, v in row.items()} for row in rows if row.get("benchmark")]


def register_match(english: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    text = (english or "").strip().lower()
    found = []
    for row in rows:
        keys = [k.strip() for k in row["en_keys"].split(";") if k.strip()]
        if text in keys:
            found.append((0, -len(text), row))
            continue
        hits = [k for k in keys if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", text)]
        if hits:
            found.append((1, -max(map(len, hits)), row))
    found.sort(key=lambda f: f[:2])
    return [{"idea": r["idea_en"], "ar_common": r["ar_common"], "ar_variants": r["ar_variants"],
             "agreement": r["agreement"], "benchmark": r["benchmark"]} for _, _, r in found[:REGISTER_ATTACH]]


def load_app_rules(directory: Path | None) -> tuple[dict | None, dict, list[str]]:
    if directory is None or not (directory / "wording_checks.tsv").exists():
        return None, {}, []
    cfg: dict = {"deny": [], "allow": {}, "abbr": set(), "brand": set(), "preposition": set(), "control": []}
    for row in read_tsv(directory / "wording_checks.tsv"):
        rule, kind, value = row["rule"], row["kind"], row["value"]
        if kind == "deny":
            cfg["deny"].append((rule, re.compile(value)))
        elif kind == "allow" and rule == "R29":
            cfg["abbr"].add(value)
        elif kind == "allow":
            cfg["allow"].setdefault(rule, set()).add(value)
        elif kind in ("brand", "preposition"):
            cfg[kind].add(value)
        elif kind == "control":
            cfg["control"].append((rule, row["source"], value, row["context"]))
        else:
            cfg[kind] = value
    cfg["register"] = load_register(directory)
    glossary, problems = {}, []
    gpath = directory / "glossary.tsv"
    for row in read_tsv(gpath) if gpath.exists() else []:
        key = (row["english"].strip().lower(), row["context"].strip())
        if not row["decider"].strip() or not row["reason"].strip():
            problems.append(f"R06|{row['english']}|{row['context']}")
        if key in glossary:
            problems.append(f"R04|{row['english']}|{row['context']}")
        glossary[key] = row["arabic"].strip()
    return cfg, glossary, problems


def bare(value: str, article: str) -> str:
    value = value.strip()
    return value[len(article):] if value.startswith(article) else value


def r_rules(source: str, value: str, context: str, cfg: dict, glossary: dict) -> set[str]:
    hits = set()
    article = cfg["article"]
    key = (source.strip().lower(), context.strip())
    if key in glossary and bare(value, article) != bare(glossary[key], article):
        hits.add("R04")
    if SHORT_VOWEL.search(value) or value.count("\u064b") > len(ADVERBIAL.findall(value)):
        hits.add("R03")
    for rule, pattern in cfg["deny"]:
        allowed = cfg["allow"].get(rule, set())
        if any(m.group(0) not in allowed for m in pattern.finditer(value)):
            hits.add(rule)
    if value != value.strip() or "  " in value:
        hits.add("R25")
    end, vend = source.rstrip()[-1:], value.rstrip()[-1:]
    if end in TERMINAL and vend != TERMINAL[end]:
        hits.add("R25")
    if end.isalnum() and vend in CLOSERS:
        hits.add("R25")
    if Counter(PLACEHOLDER.findall(source)) != Counter(PLACEHOLDER.findall(value)):
        hits.add("R26")
    starts_range = source.split(" ", 1)[0] in ("From", "To")
    if DATE_LABEL.fullmatch(source) and not starts_range and not value.startswith(cfg["date_head"]):
        hits.add("R27")
    if (cfg["hijri"] in value) != ("hijri" in source.lower()):
        hits.add("R27")
    words = value.split()
    if LABEL.fullmatch(source) and words and words[0] in cfg["preposition"] and not starts_range:
        hits.add("R10")
    if (source.isalpha() and source.istitle() and key not in glossary and len(words) == 1
            and not value.startswith(article) and not LATIN.fullmatch(value)):
        hits.add("R11")
    if INDIC_DIGIT.search(value) or any(e not in value for e in EMAIL.findall(source)):
        hits.add("R30")
    return hits


def git(repo: Path, *args: str, check: bool = True) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                         env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    if check and run.returncode != 0:
        raise GateError(f"git_failed:{' '.join(args[:3])}|{run.stderr.strip()[:200]}")
    return run.stdout


def read_at(repo: Path, ref: str, rel: str) -> str:
    if ref == WORKTREE:
        path = repo / rel
        return path.read_text(encoding="utf-8") if path.exists() else ""
    run = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel}"], capture_output=True, text=True,
                         env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    return run.stdout if run.returncode == 0 else ""


def csv_rows(text: str) -> dict[tuple[str, str], tuple[str, int]]:
    out: dict[tuple[str, str], tuple[str, int]] = {}
    reader = csv.reader(io.StringIO(text))
    previous = 0
    for row in reader:
        start, previous = previous + 1, reader.line_num
        if len(row) < 2:
            continue
        out[(row[0], row[2] if len(row) > 2 else "")] = (row[1], start)
    return out


def untrimmed(rows: dict[tuple[str, str], tuple[str, int]]) -> list[tuple[str, str, str, int]]:
    keys = {(source.replace("\\n", "\n"), context) for source, context in rows}
    out = []
    for (source, context), (value, line) in rows.items():
        loaded = (source.replace("\\n", "\n"), context)
        trimmed = (loaded[0].strip(), context.strip())
        if trimmed != loaded and trimmed not in keys:
            out.append((source, context, value, line))
    return out


def changed_files(repo: Path, base: str, head: str) -> list[str]:
    args = ["diff", "--name-only", "--no-renames", "--diff-filter=AM", base] + ([] if head == WORKTREE else [head])
    names = [n for n in git(repo, *args).splitlines() if n]
    if head == WORKTREE:
        names += [n for n in git(repo, "ls-files", "--others", "--exclude-standard").splitlines() if n]
    return sorted(set(names))


def added_lines(repo: Path, base: str, head: str, rel: str) -> list[tuple[int, str]]:
    tracked = git(repo, "ls-files", "--", rel).strip() or head != WORKTREE
    if not tracked:
        return list(enumerate(read_at(repo, head, rel).splitlines(), 1))
    args = ["diff", "-U0", "--no-color", base] + ([] if head == WORKTREE else [head]) + ["--", rel]
    out, number, in_hunk = [], 0, False
    for line in git(repo, *args).splitlines():
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            number, in_hunk = int(m.group(1)) if m else 0, True
        elif in_hunk and line.startswith("+"):
            out.append((number, line[1:]))
            number += 1
    return out


def literal_segments(line: str) -> list[str]:
    segments = []
    for m in QUOTED.finditer(line):
        s = next(g for g in m.groups() if g is not None)
        if "\\u06" in s:
            try:
                s = json.loads(f'"{s}"')
            except ValueError:
                pass
        if ARABIC.search(s):
            segments.append(s.replace("\\n", "\n"))
    if not segments and ARABIC.search(line):
        segments.append(TAG.sub(" ", line).strip())
    return segments


def call_arguments(text: str, pos: int) -> list[str]:
    args, depth, quote, start, i, end = [], 0, "", pos, pos, min(len(text), pos + CALL_WINDOW)
    while i < end:
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = ""
        elif ch in "'\"`":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                return args + [text[start:i]]
            depth -= 1
        elif ch == "," and depth == 0:
            args.append(text[start:i])
            start = i + 1
        i += 1
    return args + [text[start:i]]


def call_context(extra: list[str]) -> str:
    positional = []
    for arg in extra:
        keyword = CONTEXT_KW.match(arg)
        if keyword:
            return clean_text(keyword.group(2))
        if not KEYWORD_ARG.match(arg):
            positional.append(arg)
    literal = LITERAL_ARG.match(positional[1]) if len(positional) > 1 else None
    return clean_text(literal.group(2)) if literal else ""


def rendered_calls(text: str, lines: set[int]) -> list[tuple[int, str, str]]:
    breaks = [m.start() for m in re.finditer("\n", text)]
    out = []
    for call in _CALL_START.finditer(text):
        pos, parts = call.end(), []
        while (literal := _NEXT_LITERAL.match(text, pos)) is not None:
            parts.append(literal.group(2))
            pos = literal.end()
        if not parts:
            continue
        args = call_arguments(text, pos)
        first = bisect.bisect_left(breaks, call.start()) + 1
        last = bisect.bisect_left(breaks, pos + sum(len(a) + 1 for a in args)) + 1
        if lines.intersection(range(first, last + 1)):
            out.append((first, clean_text("".join(parts)), call_context(args[1:])))
    return out


@dataclass
class Scope:
    repo: Path
    app: str
    csv_rel: str
    base: str
    head: str
    head_rows: int
    items: list[Item]
    literal_files: int
    rendered_keys: int = 0
    rendered_rows: int = 0
    untrimmed: tuple[Item, ...] = ()
    population: str = ""
    skipped: int = 0


def resolve_base(repo: Path, base: str | None) -> str:
    if base:
        return base
    tag = subprocess.run(["git", "-C", str(repo), "describe", "--tags", "--abbrev=0"], capture_output=True, text=True)
    if tag.returncode != 0 or not tag.stdout.strip():
        raise GateError("no_base:pass --base <last released tag or commit>; the repo carries no tag to default to")
    return tag.stdout.strip()


def collect(root: str, base: str | None, head: str, lang: str) -> Scope:
    config = discover_config(root, lang)
    repo = Path(git(Path(config.app_path), "rev-parse", "--show-toplevel").strip())
    base = resolve_base(repo, base)
    csv_rel = str(Path(config.translation_file).resolve().relative_to(repo))
    head_rows = csv_rows(read_at(repo, head, csv_rel))
    base_rows = csv_rows(read_at(repo, base, csv_rel))
    items = []
    for (source, context), (value, line) in head_rows.items():
        old = base_rows.get((source, context))
        if old is None or old[0] != value:
            items.append(Item("csv", csv_rel, line, source, value, context, old[0] if old else None))
    files = [f for f in changed_files(repo, base, head)
             if Path(f).suffix in LITERAL_EXT and "/translations/" not in f"/{f}"]
    literal_files, keys, scoped = 0, set(), {(i.source, i.context) for i in items}
    rendered: list[Item] = []
    for rel in files:
        found = False
        added = added_lines(repo, base, head, rel)
        for number, text in added:
            for segment in literal_segments(text):
                items.append(Item("literal", rel, number, "", segment, ""))
                found = True
        literal_files += found
        for number, source, context in rendered_calls(read_at(repo, head, rel), {n for n, _ in added}):
            keys.add((source, context))
            key = (source, context) if (source, context) in head_rows else (source, "")
            if key in head_rows and key not in scoped:
                scoped.add(key)
                value, line = head_rows[key]
                rendered.append(Item("csv", csv_rel, line, key[0], value, key[1], None, f"{rel}:{number}"))
    resolved = sum(1 for s, c in keys if (s, c) in head_rows or (s, "") in head_rows)
    drift = tuple(Item("untrimmed", csv_rel, line, source, value, context)
                  for source, context, value, line in untrimmed(head_rows))
    return Scope(repo, config.app, csv_rel, base, head, len(head_rows), items + rendered, literal_files,
                 len(keys), resolved, drift)


def collect_strings(path: str, root: str, lang: str) -> Scope:
    try:
        config = discover_config(root, lang)
        app, repo = config.app, Path(config.app_path)
    except (SystemExit, Exception):
        app, repo = "", Path(root).resolve()
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    items, skipped = [], 0
    for number, row in enumerate(rows, 1):
        if row.get("skip"):
            skipped += 1
            continue
        where = f"{row.get('fix_in', '-')}:{row.get('app', '-')}:{row.get('surface', '-')}"
        items.append(Item("csv", where, number, row["source"], row.get("current_ar") or row["source"],
                          row.get("context", ""), where=tuple(row.get("where") or ())))
    if not rows:
        raise GateError(f"strings_empty:{path}")
    return Scope(repo, app, path, "strings", Path(path).name, len(rows), items, 0, population=path, skipped=skipped)


def scope_for(args: argparse.Namespace) -> Scope:
    if getattr(args, "strings", None):
        return collect_strings(args.strings, args.root, args.lang)
    return collect(args.root, args.base, args.head, args.lang)


def app_rules_dir(data: Path, scope_app: str, repo: Path, override: str | None) -> Path | None:
    if override:
        return Path(override)
    for candidate in (data / scope_app, repo / scope_app / "translations"):
        if (candidate / "wording_checks.tsv").exists():
            return candidate
    return None


def run_controls(cfg: dict, data: Path, app_cfg: dict | None, glossary: dict) -> tuple[int, int, list[str]]:
    caught, total, missed = 0, 0, []
    for row in read_tsv(data / "fixtures.tsv"):
        total += 1
        item = Item(row["kind"], row["path"], 0, row["source"], row["value"], row["context"])
        hit = row["rule"] in p_rules(item, cfg)
        if hit == (row["expect"] == "hit"):
            caught += 1
        else:
            missed.append(f"{row['rule']}:{row['expect']}:{row['value'][:40]}")
    total += 1
    try:
        whitelist_rows([{"rule": "waw_open", "match_kind": "value", "match": "x", "reason": ""}], "control")
        missed.append("whitelist_without_reason_accepted")
    except GateError:
        caught += 1
    total += 1
    probe = csv_rows('"Kept ",a\nKept,a\n"Lost ",b\nLost\\n,c\n')
    if [row[0] for row in untrimmed(probe)] == ["Lost ", "Lost\\n"]:
        caught += 1
    else:
        missed.append("untrimmed_source:hit:Lost")
    if app_cfg is not None:
        for rule, source, value, context in app_cfg["control"]:
            if rule not in R_RULES:
                continue
            total += 1
            if rule in r_rules(source, value, context, app_cfg, glossary):
                caught += 1
            else:
                missed.append(f"{rule}:hit:{source[:40]}")
        for row in app_cfg.get("register", []):
            if row["benchmark"] not in REGISTER_GROUND:
                continue
            total += 1
            broken = sorted(p_rules(Item("register", "", 0, row["idea_en"], row["ar_common"], ""), cfg))
            if row["benchmark"] == "hard":
                broken += [f"glossary:{k}" for k in (k.strip() for k in row["en_keys"].split(";")) if k
                           and bare(glossary.get((k, ""), ""), app_cfg["article"]) != bare(row["ar_common"], app_cfg["article"])]
            if broken:
                missed.append(f"register:{row['idea_en']}:{'+'.join(broken)}")
            else:
                caught += 1
    return caught, total, missed


def lint(args: argparse.Namespace) -> int:
    data = Path(args.data)
    cfg = load_patterns(data / "patterns.tsv")
    scope = scope_for(args)
    app_dir = app_rules_dir(data, scope.app, scope.repo, args.app_rules)
    owner = [app_dir / OWNER_WHITELIST] if app_dir and (app_dir / OWNER_WHITELIST).is_file() else []
    sheets = list(dict.fromkeys(p.resolve() for p in [data / "whitelist.tsv", *owner, *map(Path, args.whitelist)]))
    entries = load_whitelist(sheets)
    app_cfg, glossary, gproblems = load_app_rules(app_dir)
    if app_cfg is not None:
        cfg["allow"] |= app_cfg["abbr"] | app_cfg["brand"]
    caught, total, missed = run_controls(cfg, data, app_cfg, glossary)
    origins = Counter((row.get("origin") or "untagged").split(":", 1)[0] for row in read_tsv(data / "fixtures.tsv"))
    blocked, kept = [], Counter()
    for item in (*scope.items, *scope.untrimmed):
        rules = p_rules(item, cfg)
        if app_cfg is not None and item.kind == "csv":
            before = r_rules(item.source, item.base_value, item.context, app_cfg, glossary) if item.base_value is not None else set()
            rules |= r_rules(item.source, item.value, item.context, app_cfg, glossary) - before
        for rule in sorted(rules):
            if whitelisted(item, rule, entries):
                kept[rule] += 1
            else:
                blocked.append((item, rule))
    by_rule = Counter(rule for _, rule in blocked)
    rendered_added = sum(1 for i in scope.items if i.via)
    csv_changed = sum(1 for i in scope.items if i.kind == "csv") - rendered_added
    literals = len(scope.items) - csv_changed - rendered_added
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("rule\tfile\tline\tsource\tvalue\tcontext\trendered_by\n")
            for item, rule in blocked:
                f.write("\t".join((rule, item.path, str(item.line), item.source.replace("\n", " "),
                                   item.value.replace("\n", " "), item.context, item.via)) + "\n")
    verdict = "FAIL" if missed or gproblems else ("BLOCK" if blocked else "PASS")
    summary = {"verdict": verdict, "base": scope.base, "head": scope.head, "app_rules": str(app_dir or "-"),
               "consumed": {"csv_head_rows": scope.head_rows, "csv_changed": csv_changed,
                            "literal_files": scope.literal_files, "literals": literals,
                            "rendered_keys": scope.rendered_keys, "rendered_rows": scope.rendered_rows,
                            "rendered_unchanged_rows": rendered_added, "csv_untrimmed": len(scope.untrimmed),
                            "whitelist_files": len(sheets), "strings_skipped": scope.skipped},
               "control": f"{caught}/{total}", "control_missed": missed, "control_origin": dict(sorted(origins.items())), "glossary_problems": gproblems[:10],
               "blocked": len(blocked), "whitelisted": sum(kept.values()), "by_rule": dict(sorted(by_rule.items()))}
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
    else:
        print(f"verdict:{verdict} base:{scope.base} head:{scope.head} app_rules:{app_dir or '-'}")
        print(f"consumed:csv_head_rows={scope.head_rows} csv_changed={csv_changed} "
              f"literal_files={scope.literal_files} literals={literals} rendered_keys={scope.rendered_keys} "
              f"rendered_rows={scope.rendered_rows} rendered_unchanged_rows={rendered_added} "
              f"csv_untrimmed={len(scope.untrimmed)} whitelist_files={len(sheets)}")
        if scope.population:
            print(f"strings:{scope.population} rows={scope.head_rows} linted={len(scope.items)} skipped={scope.skipped}")
        print(f"control:{caught}/{total} caught" + (f" missed:{','.join(missed)}" if missed else ""))
        print("control_origin:" + " ".join(f"{k}={n}" for k, n in sorted(origins.items())))
        for problem in gproblems[:10]:
            print(f"glossary_problem:{problem}")
        print(f"blocked:{len(blocked)} whitelisted:{sum(kept.values())}")
        print("by_rule:" + " ".join(f"{r}:{n}" for r, n in sorted(by_rule.items())))
        for item, rule in blocked[: args.list]:
            via = f"|rendered_by:{item.via}" if item.via else ""
            print(f"hit|{item.path}:{item.line}|{rule}|{item.value.replace(chr(10), ' ')[:160]}{via}")
    if missed or gproblems:
        return 2
    return 1 if blocked else 0


def item_id(*parts: str) -> str:
    return hashlib.sha1("\x1f".join(parts).encode("utf-8")).hexdigest()[:12]


def callers(repo: Path, head: str, source: str, limit: int) -> list[str]:
    needle = source.split("\n", 1)[0].strip()
    if len(needle) < 4 or limit <= 0:
        return []
    args = ["grep", "-n", "-I", "-F", "-e", needle] + ([] if head == WORKTREE else [head]) + ["--", ".", ":!*.csv", ":!*/translations/*"]
    out = []
    for line in git(repo, *args, check=False).splitlines()[:limit]:
        parts = line.split(":", 2 if head == WORKTREE else 3)
        out.append(":".join(parts[:2] if head == WORKTREE else parts[1:3]))
    return out


def judge_pack(args: argparse.Namespace) -> int:
    data = Path(args.data)
    scope = scope_for(args)
    cfg = load_patterns(data / "patterns.tsv")
    app_dir = app_rules_dir(data, scope.app, scope.repo, args.app_rules)
    register = load_register(app_dir)
    rows = []
    for item in scope.items:
        rows.append({"id": item_id(item.kind, item.path, str(item.line), item.value), "kind": item.kind,
                     "file": f"{item.path}:{item.line}", "english": item.source, "context": item.context,
                     "arabic": item.value, "base_arabic": item.base_value, "rendered_by": item.via or None,
                     "callers": list(item.where) if scope.population else
                     callers(scope.repo, scope.head, item.source, args.callers) if item.source else [],
                     "lint": sorted(p_rules(item, cfg))})
    controls, rulings, origins = {}, {}, Counter()
    for row in read_tsv(data / "judge-controls.tsv"):
        cid = item_id("control", row["english"], row["arabic"])
        controls[cid] = row["expect"]
        if row.get("ruling"):
            rulings[cid] = row["ruling"]
        origins[(row.get("origin") or "untagged").split(":", 1)[0]] += 1
        rows.append({"id": cid, "kind": "csv", "file": "-", "english": row["english"], "context": row["context"],
                     "arabic": row["arabic"], "base_arabic": None, "callers": [row["caller_note"]], "lint": []})
    attached = 0
    for row in rows:
        entries = register_match(row["english"], register)
        if entries:
            row["register"] = entries
            attached += 1
    rows.sort(key=lambda r: r["id"])
    out = Path(args.out)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    Path(f"{out}.controls.json").write_text(json.dumps({"ids": controls, "rulings": rulings}), encoding="utf-8")
    print(f"pack:{out} rows:{len(rows)} real:{len(scope.items)} rendered_keys:{scope.rendered_keys} "
          f"rendered_rows:{scope.rendered_rows} rendered_unchanged_rows:{sum(1 for i in scope.items if i.via)} "
          f"controls:{len(controls)} base:{scope.base} head:{scope.head}")
    print(f"register:{app_dir / REGISTER if register else '-'} entries:{len(register)} attached_rows:{attached} "
          "controls_by_origin:" + ",".join(f"{k}={n}" for k, n in sorted(origins.items())))
    return 0


def judge_verdict(args: argparse.Namespace) -> int:
    pack = {r["id"]: r for r in map(json.loads, Path(args.pack).read_text(encoding="utf-8").splitlines()) if r}
    sidecar = json.loads(Path(f"{args.pack}.controls.json").read_text(encoding="utf-8"))
    controls, rulings = sidecar["ids"], sidecar.get("rulings", {})
    verdicts, bad = {}, []
    if not Path(args.verdicts).is_file():
        raise GateError(f"verdicts missing|file:{args.verdicts}")
    for line in Path(args.verdicts).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("verdict") not in JUDGE_VERDICTS or row.get("id") not in pack:
            bad.append(f"{row.get('id')}:{row.get('verdict')}")
            continue
        verdicts[row["id"]] = row
    missing = [i for i in pack if i not in verdicts]
    control_missed = [c for c, expect in controls.items()
                      if c in verdicts and (verdicts[c]["verdict"] == "native") != (expect == "native")]
    control_caught = len(controls) - len(control_missed) - sum(1 for c in controls if c not in verdicts)
    flagged = [verdicts[i] for i in pack if i not in controls and i in verdicts and verdicts[i]["verdict"] != "native"]
    broken = bool(missing or bad or control_caught < len(controls))
    verdict = "FAIL" if broken else ("BLOCK" if flagged else "PASS")
    print(f"verdict:{verdict} pack:{len(pack)} verdicts:{len(verdicts)} missing:{len(missing)} invalid:{len(bad)} "
          f"control:{control_caught}/{len(controls)} caught non_native:{len(flagged)}")
    named = [c for c, r in rulings.items() if controls[c] != "native" and c in verdicts
             and re.search(rf"(?<![a-z0-9]){re.escape(r)}(?![0-9])", verdicts[c].get("reason", "").lower())]
    print(f"control_ruling_named:{len(named)}/{sum(1 for c in rulings if controls[c] != 'native')} advisory")
    for row in flagged[: args.list]:
        item = pack[row["id"]]
        print(f"hit|{item['file']}|{row['verdict']}|{item['arabic'][:120]}|better:{row.get('better', '')[:120]}")
    for entry in bad[:10]:
        print(f"invalid|{entry}")
    if broken:
        return 2
    return 1 if flagged else 0


def default_data() -> str:
    return os.environ.get("ARABIC_GATE_DATA") or str(Path.home() / ".claude" / "data" / "arabic-gate")


def scope_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", default=".", help="Frappe app repo or project root")
    parser.add_argument("--base", default=None, help="Last released tag or commit; defaults to the newest tag")
    parser.add_argument("--head", default=WORKTREE, help="Ref to read, or WORKTREE for the files on disk (default)")
    parser.add_argument("--lang", default="ar", help="Translation language (default ar)")
    parser.add_argument("--data", default=default_data(), help="Gate data directory: patterns, whitelist, fixtures")
    parser.add_argument("--strings", default=None, help="strings.jsonl from visible-strings: read this population instead of the git diff since --base")


def add_arguments(sub) -> None:
    lint_parser = sub.add_parser("arabic-lint", help="Block literal Arabic, second person policy text and untranslated English in rows and literals changed since a base, and in every row a changed line renders through a translate call")
    scope_arguments(lint_parser)
    lint_parser.add_argument("--app-rules", default=None, help="Directory holding the app wording_checks.tsv and glossary.tsv")
    lint_parser.add_argument("--whitelist", action="append", default=[], help="Extra whitelist TSV; every entry carries a reason; the app rules directory whitelist-owner.tsv loads without this flag")
    lint_parser.add_argument("--list", type=int, default=40, help="Hits printed (default 40)")
    lint_parser.add_argument("--out", default=None, help="Write every blocked hit as TSV")
    lint_parser.add_argument("--json", action="store_true", help="Print the summary as JSON")
    pack_parser = sub.add_parser("arabic-judge-pack", help="Write the changed Arabic strings and every row a changed line renders, their English and callers, mixed with seeded controls, for the judge agent")
    scope_arguments(pack_parser)
    pack_parser.add_argument("--out", required=True, help="Pack JSONL path; the control sidecar lands beside it")
    pack_parser.add_argument("--callers", type=int, default=3, help="Caller lines per English source (default 3)")
    pack_parser.add_argument("--app-rules", default=None, help="Directory holding the app saudi-register.tsv; defaults to the app rules directory")
    verdict_parser = sub.add_parser("arabic-judge-verdict", help="Block on any non-native judge verdict; fail on a missing verdict or a missed control")
    verdict_parser.add_argument("--pack", required=True, help="Pack JSONL written by arabic-judge-pack")
    verdict_parser.add_argument("--verdicts", required=True, help="Judge JSONL: id, verdict, reason, better")
    verdict_parser.add_argument("--list", type=int, default=40, help="Hits printed (default 40)")


VERBS = {"arabic-lint": lint, "arabic-judge-pack": judge_pack, "arabic-judge-verdict": judge_verdict}


def run(args: argparse.Namespace) -> int:
    try:
        return VERBS[args.command](args)
    except GateError as exc:
        print(f"verdict:FAIL error:{exc}")
        return 2
