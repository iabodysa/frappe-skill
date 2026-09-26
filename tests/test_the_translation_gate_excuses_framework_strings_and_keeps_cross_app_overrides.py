# Copyright (c) 2026, iabodysa

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
frappe_pipes = importlib.import_module("frappe_pipes")

DOCTYPE = {
    "doctype": "DocType",
    "name": "Leave Slip",
    "fields": [
        {"fieldname": "city", "fieldtype": "Data", "label": "City"},
        {"fieldname": "reason", "fieldtype": "Data", "label": "Reason For Leave"},
        {"fieldname": "portal", "fieldtype": "Data", "label": "Via Portal"},
    ],
}

FRAPPE_AR_PO = (
    'msgid ""\nmsgstr "Language: ar\\n"\n\n'
    'msgid "City"\nmsgstr "مدينة"\n\n'
    'msgid "Reason For Leave"\nmsgstr ""\n'
)

HELPDESK_POT = (
    'msgid ""\nmsgstr ""\n\n'
    'msgid "Customer"\nmsgstr ""\n\n'
    'msgid "Via Portal"\nmsgstr ""\n'
)


def _repo(root: Path, rows: tuple[str, ...]) -> Path:
    repo = root / "repo"
    doctype = repo / "demoapp" / "demo" / "doctype" / "leave_slip"
    doctype.mkdir(parents=True)
    (doctype / "leave_slip.json").write_text(json.dumps(DOCTYPE), encoding="utf-8")
    (repo / "demoapp" / "modules.txt").write_text("Demo\n", encoding="utf-8")
    translations = repo / "demoapp" / "translations"
    translations.mkdir()
    (translations / "ar.csv").write_text(
        "".join(f"{source},AR-{index}\n" for index, source in enumerate(rows)), encoding="utf-8")
    return repo


def _bench(root: Path, carries_app: bool) -> Path:
    bench = root / "bench"
    (bench / "sites").mkdir(parents=True)
    (bench / "sites" / "apps.txt").write_text("frappe\nhelpdesk\ndemoapp\n", encoding="utf-8")
    frappe_locale = bench / "apps" / "frappe" / "frappe" / "locale"
    frappe_locale.mkdir(parents=True)
    (frappe_locale / "ar.po").write_text(FRAPPE_AR_PO, encoding="utf-8")
    helpdesk_locale = bench / "apps" / "helpdesk" / "helpdesk" / "locale"
    helpdesk_locale.mkdir(parents=True)
    (helpdesk_locale / "main.pot").write_text(HELPDESK_POT, encoding="utf-8")
    if carries_app:
        (bench / "apps" / "demoapp" / "demoapp").mkdir(parents=True)
    return bench


def _gate(repo: Path, bench: Path) -> tuple[int, dict]:
    out = io.StringIO()
    with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)}), \
            contextlib.redirect_stdout(out):
        code = frappe_pipes.run_check_translations(root=str(repo), lang="ar", as_json=True)
    return code, json.loads(out.getvalue())


class TheTranslationGateReadsTheBenchThatCarriesTheApp(unittest.TestCase):

    def test_a_string_the_framework_translates_is_excused_and_an_uncovered_one_stays_missing(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ("Leave Slip",))
            code, payload = _gate(repo, _bench(Path(raw), carries_app=True))
            self.assertEqual(payload["framework_excused"], ["City"])
            self.assertEqual(payload["missing"], ["Reason For Leave", "Via Portal"],
                             "a string frappe lists untranslated, or only another app lists, "
                             "was excused as framework-translated")
            self.assertEqual(payload["missing_count"], 2)
            self.assertEqual(code, 1)

    def test_a_row_overriding_another_installed_app_is_live_and_an_unused_row_stays_stale(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ("Customer", "Gone Wording"))
            code, payload = _gate(repo, _bench(Path(raw), carries_app=True))
            self.assertEqual(payload["overrides"], ["Customer"])
            self.assertEqual(payload["stale"], ["Gone Wording"],
                             "a row no app on the bench carries was not reported stale")
            self.assertEqual(payload["stale_count"], 1)
            self.assertEqual(code, 1)

    def test_the_gate_passes_once_only_excused_strings_and_overrides_remain(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ("Customer", "Leave Slip", "Reason For Leave", "Via Portal"))
            code, payload = _gate(repo, _bench(Path(raw), carries_app=True))
            self.assertEqual((payload["missing_count"], payload["stale_count"]), (0, 0))
            self.assertEqual((payload["framework_excused_count"], payload["override_count"]),
                             (1, 1))
            self.assertTrue(payload["passed"])
            self.assertEqual(code, 0)
            self.assertFalse((repo / ".ctl").exists(), "the gate wrote into the repo it scored")

    def test_a_bench_that_does_not_carry_the_app_excuses_nothing_and_says_why(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ("Customer",))
            search = mock.patch("bench_source.SEARCH_ROOTS", (str(Path(raw) / "none"),))
            with search:
                code, payload = _gate(repo, _bench(Path(raw), carries_app=False))
            self.assertIn("City", payload["missing"])
            self.assertEqual(payload["stale"], ["Customer"])
            self.assertEqual((payload["framework_excused_count"], payload["override_count"]),
                             (0, 0))
            self.assertIn("demoapp", payload["bench_error"])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
