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

HRMS_PO = (
    'msgid ""\nmsgstr "Language: ar\\n"\n\n'
    'msgid "Actual Amount"\nmsgstr "الكمية الفعلية"\n\n'
    'msgid "Leave Type"\nmsgstr "نوع الإجازة"\n\n'
    'msgid "Shift Request"\nmsgstr ""\n\n'
)


def _repo(root: Path, csv_rows: list[str], judged: list[str] | None) -> Path:
    repo = root / "repo"
    (repo / "demoapp").mkdir(parents=True)
    (repo / "demoapp" / "modules.txt").write_text("Demo\n", encoding="utf-8")
    translations = repo / "demoapp" / "translations"
    translations.mkdir()
    (translations / "ar.csv").write_text("".join(f"{row}\n" for row in csv_rows),
                                         encoding="utf-8")
    if judged is not None:
        (translations / "ar.library-judged.tsv").write_text(
            "english\tapp\tverdict\trule\n" + "".join(f"{row}\n" for row in judged),
            encoding="utf-8")
    return repo


def _bench(root: Path) -> Path:
    bench = root / "bench"
    (bench / "sites").mkdir(parents=True)
    (bench / "sites" / "apps.txt").write_text("frappe\ndemoapp\nhrms\n", encoding="utf-8")
    (bench / "apps" / "frappe" / "frappe" / "locale").mkdir(parents=True)
    (bench / "apps" / "demoapp" / "demoapp").mkdir(parents=True)
    locale = bench / "apps" / "hrms" / "hrms" / "locale"
    locale.mkdir(parents=True)
    (locale / "ar.po").write_text(HRMS_PO, encoding="utf-8")
    return bench


def _gate(repo: Path, bench: Path) -> dict:
    out = io.StringIO()
    with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)}), \
            contextlib.redirect_stdout(out):
        frappe_pipes.run_check_translations(root=str(repo), lang="ar", as_json=True)
    return json.loads(out.getvalue())


class TheTranslationGateReportsALibraryStringUntilTheAppOverridesOrKeepsIt(unittest.TestCase):

    def test_an_unjudged_shipped_value_and_an_absent_one_are_both_reported(self):
        with tempfile.TemporaryDirectory() as raw:
            payload = _gate(_repo(Path(raw), [], None), _bench(Path(raw)))
            self.assertEqual(payload["library_gap_unjudged"],
                             {"Actual Amount": "hrms", "Leave Type": "hrms"})
            self.assertEqual(payload["library_gap_absent_count"], 1)
            self.assertEqual(payload["library_gap_by_app"],
                             {"hrms": {"absent": 1, "unjudged": 2}})

    def test_an_override_row_and_a_kept_verdict_each_close_their_string(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ["Actual Amount,المبلغ الفعلي"],
                         ["Leave Type\thrms\tkept\tR09"])
            payload = _gate(repo, _bench(Path(raw)))
            self.assertEqual(payload["library_gap_unjudged"], {})
            self.assertEqual(payload["library_kept_count"], 1)
            self.assertEqual(payload["library_gap_absent_count"], 1)

    def test_a_judged_row_without_its_rule_is_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), [], ["Leave Type\thrms\tkept\t"])
            with self.assertRaises(SystemExit):
                _gate(repo, _bench(Path(raw)))


if __name__ == "__main__":
    unittest.main()
