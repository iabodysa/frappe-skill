# Copyright (c) 2026, iabodysa

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

SCRIPT = Path(__file__).resolve().parent / "dir_check.js"
LANG_KEY = "_lang"
CONTROLS = (
    ("desk", "good-ar.html", "ar", ()),
    ("desk", "good-en.html", "en", ()),
    ("desk", "desk-inherit-ar.html", "ar", ()),
    ("desk", "desk-frappe-own-ar.html", "ar", ()),
    ("desk", "bad-ar.html", "ar", ("html_dir_attr", "body_direction", "arabic_not_right_aligned", "ltr_token_not_isolated")),
    ("desk", "bad-en.html", "en", ("html_dir_attr", "html_direction")),
    ("desk", "desk-hardcoded-ar.html", "ar", ("hardcoded_dir", "hardcoded_align")),
    ("webform", "webform-good.html", "", ()),
    ("webform", "webform-fixed-rtl.html", "", ("html_dir_attr",)),
    ("webform", "webform-drops-key.html", "", ("lang_key_dropped",)),
)


def check_page(page, lang: str) -> dict:
    return page.evaluate(SCRIPT.read_text(encoding="utf-8"), lang)


def with_lang(url: str, lang: str) -> str:
    parts = urlsplit(url)
    query = {k: v for k, v in parse_qs(parts.query).items() if k != LANG_KEY}
    query[LANG_KEY] = [lang]
    return urlunsplit(parts._replace(query=urlencode(query, doseq=True)))


def visit(page, url: str, lang: str, wait_selector: str | None) -> dict:
    response = page.goto(url, wait_until="networkidle")
    if wait_selector:
        page.wait_for_selector(wait_selector, timeout=15000)
    result = check_page(page, lang)
    result.update(status=response.status if response else None, lang=lang, requested=url)
    return result


def webform_states(page, url: str, wait_selector: str | None) -> list[dict]:
    states = []
    for lang in ("ar", "en"):
        result = visit(page, with_lang(url, lang), lang, wait_selector)
        kept = parse_qs(urlsplit(page.url).query).get(LANG_KEY, [""])[0]
        if kept != lang:
            result["fails"].append(f"lang_key_dropped:{LANG_KEY}={kept or '-'}|want:{lang}|url:{page.url}")
            result["ok"] = False
        states.append(result)
    return states


def default_fixtures() -> Path:
    data = os.environ.get("ARABIC_GATE_DATA") or str(Path.home() / ".claude" / "data" / "arabic-gate")
    return Path(data) / "dir-fixtures"


def run_controls(page, fixtures: Path) -> tuple[int, int, list[str]]:
    caught, total, missed = 0, 0, []
    for mode, name, lang, expected in CONTROLS:
        url = (fixtures / name).as_uri()
        results = webform_states(page, url, None) if mode == "webform" else [visit(page, url, lang, None)]
        kinds = {f.split(":", 1)[0] for r in results for f in r["fails"]}
        if not expected:
            total += 1
            clean = all(r["ok"] for r in results)
            caught += clean
            if not clean:
                missed.append(f"{name}:clean_page_failed:{','.join(sorted(kinds))}")
        for kind in expected:
            total += 1
            caught += kind in kinds
            if kind not in kinds:
                missed.append(f"{name}:{kind}")
    return caught, total, missed


def run(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    if args.url and not args.lang:
        print("verdict:FAIL error:--lang names ar or en for each --url")
        return 2
    surfaces = list(zip(args.url, args.lang)) if len(args.lang) == len(args.url) else [(u, args.lang[0]) for u in args.url]
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(storage_state=args.storage_state, viewport={"width": args.width, "height": 900})
        page = context.new_page()
        caught, total, missed = run_controls(page, Path(args.fixtures))
        for url, lang in surfaces:
            rows.append(visit(page, url, lang, args.wait_selector))
        for url in args.webform:
            rows.extend(webform_states(page, url, args.wait_selector))
        browser.close()
    failed = sum(1 for r in rows if not r["ok"])
    verdict = "FAIL" if missed else ("BLOCK" if failed else "PASS")
    print(f"verdict:{verdict} surfaces:{len(rows)} failed:{failed} control:{caught}/{total} caught"
          + (f" missed:{','.join(missed)}" if missed else ""))
    for r in rows:
        print(f"surface|{r['requested']}|{r['lang']}|status:{r['status']}|{'pass' if r['ok'] else 'fail'}|blocks:{r['blocks']}|tokens:{r['tokens']}")
        for f in r["fails"]:
            print(f"  fail|{f[:300]}")
    if args.json:
        print(json.dumps({"verdict": verdict, "control": f"{caught}/{total}", "surfaces": rows}, ensure_ascii=False))
    if missed:
        return 2
    return 1 if failed else 0


def add_arguments(sub) -> None:
    parser = sub.add_parser("dir-check", help="Desk: inherited direction, no hardcoded dir or align; web form: both _lang states, rtl Arabic, ltr English, key kept")
    parser.add_argument("--url", action="append", default=[], help="Desk surface URL; repeat per surface; none runs the controls alone")
    parser.add_argument("--lang", action="append", default=[], help="ar or en; one for all --url or one per --url")
    parser.add_argument("--webform", action="append", default=[], help="Web form URL; checked at _lang=ar and _lang=en")
    parser.add_argument("--storage-state", default=None, help="Playwright storage state JSON holding the login session")
    parser.add_argument("--wait-selector", default=None, help="Selector to wait for before checking")
    parser.add_argument("--width", type=int, default=390, help="Viewport width (default 390, the phone)")
    parser.add_argument("--fixtures", default=str(default_fixtures()), help="Directory of control pages")
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON")
