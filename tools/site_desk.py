# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import bench_source

PROBE = Path(__file__).resolve().parent / "site_desk_probe.py"
PLANTED = "Zz Gate Control Untranslated"
KNOWN = "Save"
MISSING = ("missing", "same")


def add_arguments(sub) -> None:
    parser = sub.add_parser(
        "check-site-desk",
        help="Resolve every desk record string a staff role meets on a site through get_all_translations; read-only",
    )
    parser.add_argument("--site", required=True, help="Site on the bench FRAPPE_BENCH_ROOT names, or the one bench that serves it")
    parser.add_argument("--lang", required=True, help="Language code resolved through get_all_translations, e.g. ar")
    parser.add_argument("--role", action="append", required=True, help="Staff role whose desk is read; repeat per role")
    parser.add_argument("--workspace", action="append", default=[], help="Narrow to these public workspaces; default every public one a role meets")
    parser.add_argument("--dashboard", action="append", default=[], help="Add a Dashboard no workspace or sidebar links")
    parser.add_argument("--max-missing", type=int, default=0, metavar="INT", help="Fail when missing strings exceed this (default 0)")
    parser.add_argument("--max-unreadable", type=int, default=0, metavar="INT", help="Fail when role read refusals exceed this (default 0)")
    parser.add_argument("--control-known", default=KNOWN, help=f"A string the language must translate (default {KNOWN!r})")
    parser.add_argument("--out", default=None, help="Write every missing string and every role read refusal as TSV")
    parser.add_argument("--limit", type=int, default=40, help="Rows printed per list (default 40)")
    parser.add_argument("--json", action="store_true", help="Print the verdict and every row as JSON")


def bench_for(site: str) -> Path:
    declared = os.environ.get("FRAPPE_BENCH_ROOT")
    return Path(declared).expanduser().resolve() if declared else bench_source.bench_root_for_site(site)


def probe(bench: Path, request: dict, timeout: int = 900, script: Path = PROBE) -> tuple[dict | None, str]:
    python = bench / "env" / "bin" / "python"
    sites = bench / "sites"
    if not python.is_file():
        return None, f"no bench python at {python}"
    if not (sites / request["site"] / "site_config.json").is_file():
        return None, f"no site {request['site']} under {sites}"
    request = dict(request, sites_path=str(sites))
    with tempfile.TemporaryDirectory(prefix="check-site-desk-") as scratch:
        out = Path(scratch) / "result.json"
        run = subprocess.run([str(python), "-I", str(script), json.dumps(request), str(out)],
                             cwd=sites, capture_output=True, text=True, timeout=timeout, check=False)
        if run.returncode != 0 or not out.is_file():
            tail = "\n".join((run.stderr or run.stdout).strip().splitlines()[-20:])
            return None, f"probe exit {run.returncode}\n{tail}"
        return json.loads(out.read_text(encoding="utf-8")), ""


def evaluate(result: dict, *, planted: str, known: str, max_missing: int, max_unreadable: int) -> dict:
    status = {row["src"]: row["status"] for row in result["rows"]}
    controls = [("planted", planted, "missing"), ("known", known, "ok")]
    missed = [f"{name}:{src}:{status.get(src, 'absent')}" for name, src, want in controls if status.get(src) != want]
    real = [row for row in result["rows"] if row["surfaces"] != ["control"]]
    missing = [row for row in real if row["status"] in MISSING]
    refused = [row for row in result["role_reads"] if not row["read"]]
    counts = {kind: sum(1 for row in real if row["status"] == kind) for kind in ("ok", "native", "missing", "same")}
    broken = list(result.get("errors", []))
    if not real:
        broken.append("consumed_zero_strings")
    if not result.get("dict_size"):
        broken.append("empty_translation_dict")
    if result.get("db_writes"):
        broken.append(f"db_writes:{result['db_writes']}")
    if missed or broken:
        verdict = "BROKEN"
    elif len(missing) > max_missing or len(refused) > max_unreadable:
        verdict = "FAIL"
    else:
        verdict = "PASS"
    return {
        "verdict": verdict, "control": f"{len(controls) - len(missed)}/{len(controls)}",
        "control_missed": missed, "broken": broken, "strings": len(real), "counts": counts,
        "missing": missing, "refused": refused, "checked_reads": len(result["role_reads"]),
        "max_missing": max_missing, "max_unreadable": max_unreadable,
    }


def write_tsv(path: Path, verdict: dict) -> None:
    lines = ["kind\tstatus_or_role\tsrc_or_name\tsurfaces_or_source\twhere_or_rule"]
    for row in verdict["missing"]:
        lines.append("\t".join(["missing", row["status"], row["src"], ",".join(row["surfaces"]), ";".join(row["where"])]))
    for row in verdict["refused"]:
        lines.append("\t".join(["refused", row["role"], f"{row['kind']}:{row['name']}", row["source"], row["rule"]]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render(result: dict, verdict: dict, roles: list[str], limit: int, out: str | None) -> list[str]:
    consumed = ",".join(f"{key}={value}" for key, value in result["consumed"].items())
    counts = verdict["counts"]
    lines = [
        f"verdict:{verdict['verdict']} site:{result['site']} lang:{result['lang']} roles:{','.join(roles)}"
        f" control:{verdict['control']} caught dict:{result['dict_size']} cache:{result['cache']}"
        f" frappe:{result['frappe_version']} db_writes:{result.get('db_writes', '-')}",
        f"consumed:{consumed},strings={verdict['strings']},skipped_no_letter={result['skipped_no_letter']}"
        f",dangling={len(result['dangling'])}",
        f"missing:{len(verdict['missing'])}/{verdict['max_missing']} no_key={counts['missing']}"
        f" same_as_source={counts['same']} ok={counts['ok']} native={counts['native']}",
        f"role_read:{len(verdict['refused'])}/{verdict['checked_reads']} refused max:{verdict['max_unreadable']}",
    ]
    lines += [f"broken|{item}" for item in verdict["broken"] + verdict["control_missed"]]
    lines += [f"dangling|{item}" for item in result["dangling"][:limit]]
    for row in verdict["missing"][:limit]:
        lines.append(f"missing|{row['status']}|{row['src']}|{','.join(row['surfaces'])}|{';'.join(row['where'])}")
    for row in verdict["refused"][:limit]:
        lines.append(f"refused|{row['role']}|{row['kind']}|{row['name']}|{row['source']}|{row['rule']}")
    hidden = max(0, len(verdict["missing"]) - limit) + max(0, len(verdict["refused"]) - limit)
    if hidden:
        lines.append(f"more:{hidden} rows" + (f" in {out}" if out else "; pass --out to keep them all"))
    if out:
        lines.append(f"out:{out}")
    return lines


def run(args: argparse.Namespace) -> int:
    try:
        bench = bench_for(args.site)
    except ValueError as exc:
        print(f"verdict:BROKEN error:{exc}")
        return 2
    request = {"site": args.site, "lang": args.lang, "roles": args.role, "workspaces": args.workspace,
               "dashboards": args.dashboard, "planted": PLANTED, "known": args.control_known}
    result, error = probe(bench, request)
    if result is None:
        print(f"verdict:BROKEN bench:{bench} error:{error}")
        return 2
    verdict = evaluate(result, planted=PLANTED, known=args.control_known,
                       max_missing=args.max_missing, max_unreadable=args.max_unreadable)
    if args.out:
        write_tsv(Path(args.out), verdict)
    if args.json:
        print(json.dumps({"bench": str(bench), **{k: v for k, v in result.items() if k != "rows"}, **verdict},
                         ensure_ascii=False, separators=(",", ":")))
    else:
        print("\n".join(render(result, verdict, args.role, args.limit, args.out)))
    return {"PASS": 0, "FAIL": 1}.get(verdict["verdict"], 2)
