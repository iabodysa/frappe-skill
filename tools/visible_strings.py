# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import site_desk

PROBE = Path(__file__).resolve().parent / "visible_strings_probe.py"
FMT = ("fmt:population | sep:| | keys:q1 doctype,app,versions,views,distinct_users; q2 kind,name,app,label;"
       " q3 doctype,name,hits,app; q4 index,app; q5 source,label,doctype,fieldname")


def add_arguments(sub) -> None:
    parser = sub.add_parser(
        "visible-strings",
        help="Compute the strings staff meet on a site from its own activity, with their Arabic, supplier and fix home; read-only; population.md ends with q5|counts (all rows) and q5|site_made (the rows whose origin is the site itself)",
    )
    parser.add_argument("--site", required=True, help="Site on the bench FRAPPE_BENCH_ROOT names, or the one bench that serves it")
    parser.add_argument("--days", type=int, default=90, help="Activity window in days (default 90)")
    parser.add_argument("--out", required=True, help="Directory for population.md and strings.jsonl")
    parser.add_argument("--lang", default="ar", help="Language resolved through the installed merge order (default ar)")
    parser.add_argument("--anchor-app", default="afmco", dest="anchor", help="App whose CSV takes a fix (default afmco)")
    parser.add_argument("--expect-doctype", action="append", default=[], help="Control: a DocType q1 must list; repeat")
    parser.add_argument("--expect-string", action="append", default=[], help="Control: a source strings.jsonl must carry; repeat")
    parser.add_argument("--write-control", action="store_true", help="Attempt one zero-row UPDATE inside the read-only transaction and require the database to refuse it")


def population_lines(result: dict) -> list[str]:
    lines = [f"{FMT} | scope:{result['site']} read-only {result['days']}d excl:Administrator,Guest"
             f" | cutoff:{result['cutoff']} | frappe:{result['frappe_version']} | tool:frappe-pipes visible-strings"]
    lines += [f"q4|{index}|{app}" for index, app in enumerate(result["q4"])]
    lines += ["q1|" + "|".join(map(str, row)) for row in result["q1"]]
    lines += ["q2|" + "|".join(map(str, row)) for row in result["q2"]]
    if result["q3_unknown"]:
        lines.append(f"q3|unknown|{result['q3_unknown']}")
    lines += ["q3|" + "|".join(map(str, row)) for row in result["q3"]]
    lines += ["q5|" + "|".join(map(str, row[:4])) for row in result["q5"]]
    kinds = Counter(row[0] for row in result["q5"])
    site_made = Counter(row[0] for row in result["q5"] if row[4] == "site")
    q3 = "unknown" if result["q3_unknown"] else len(result["q3"])
    lines.append(f"q5|counts|q1|{len(result['q1'])}|q2|{len(result['q2'])}|q3|{q3}"
                 f"|custom_field|{kinds['custom_field']}|property_setter|{kinds['property_setter']}")
    lines.append(f"q5|site_made|custom_field|{site_made['custom_field']}|property_setter|{site_made['property_setter']}")
    return lines


def summarize(result: dict, expect_doctypes: list[str], expect_strings: list[str]) -> dict:
    rows = result["strings"]
    fix = Counter(row["fix_in"] for row in rows)
    supplier = Counter(row["supplier"] for row in rows)
    doctypes = {row[0] for row in result["q1"]}
    sources = {row["source"] for row in rows}
    controls = [(f"q4_lists:{result['anchor']}", result["anchor"] in result["q4"]),
                ("q1_nonzero", bool(result["q1"])), ("strings_nonzero", bool(rows)),
                ("db_writes_zero", result.get("db_writes") == 0), ("read_only_session", bool(result.get("read_only")))]
    controls += [(f"q1_has:{name}", name in doctypes) for name in expect_doctypes]
    controls += [(f"string_has:{text}", text in sources) for text in expect_strings]
    if "write_control" in result:
        controls.append(("write_refused", result["write_control"].startswith("refused")))
    missed = [name for name, ok in controls if not ok]
    return {"verdict": "BROKEN" if missed else "PASS", "control": f"{len(controls) - len(missed)}/{len(controls)}",
            "missed": missed, "fix_in": dict(sorted(fix.items())), "supplier": dict(sorted(supplier.items())),
            "missing_ar": sum(1 for row in rows if row["supplier"] == "none")}


def render(result: dict, verdict: dict, out: Path) -> list[str]:
    q3 = f"unknown reason:{result['q3_unknown']}" if result["q3_unknown"] else str(len(result["q3"]))
    merge = result["merge"]
    consumed = ",".join(f"{k}={v}" for k, v in result["consumed"].items())
    return [
        f"verdict:{verdict['verdict']} site:{result['site']} days:{result['days']} cutoff:{result['cutoff']}"
        f" control:{verdict['control']} db_writes:{result.get('db_writes')} read_only:{result.get('read_only')}"
        + (f" write_control:{result['write_control']}" if "write_control" in result else ""),
        f"q1:{len(result['q1'])} q2:{len(result['q2'])} q3:{q3} q4:{','.join(result['q4'])}"
        f" q5:{len(result['q5'])}",
        f"consumed:{consumed}",
        f"merge:layers={','.join(f'{n}={c}' for n, c in merge['layers'])} merged={merge['merged']}"
        f" framework_dict={merge['framework_dict']} drift={merge['drift']}",
        f"strings:{len(result['strings'])} missing_ar:{verdict['missing_ar']} fix_in:"
        + ",".join(f"{k}={v}" for k, v in verdict["fix_in"].items())
        + " supplier:" + ",".join(f"{k}={v}" for k, v in verdict["supplier"].items()),
        *[f"broken|{name}" for name in verdict["missed"]],
        f"out:{out / 'population.md'} {out / 'strings.jsonl'}",
    ]


def run(args: argparse.Namespace) -> int:
    try:
        bench = site_desk.bench_for(args.site)
    except ValueError as exc:
        print(f"verdict:BROKEN error:{exc}")
        return 2
    request = {"site": args.site, "days": args.days, "lang": args.lang, "anchor": args.anchor,
               "write_control": args.write_control}
    result, error = site_desk.probe(bench, request, script=PROBE)
    if result is None:
        print(f"verdict:BROKEN bench:{bench} error:{error}")
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "population.md").write_text("\n".join(population_lines(result)) + "\n", encoding="utf-8")
    with (out / "strings.jsonl").open("w", encoding="utf-8") as handle:
        for row in result["strings"]:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    verdict = summarize(result, args.expect_doctype, args.expect_string)
    print("\n".join(render(result, verdict, out)))
    return 0 if verdict["verdict"] == "PASS" else 2
