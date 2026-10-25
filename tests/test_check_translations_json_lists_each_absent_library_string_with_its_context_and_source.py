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
    '#: hrms/hr/doctype/leave_type/leave_type.json\n'
    'msgid "Leave Type"\nmsgstr "نوع الإجازة"\n\n'
    '#: hrms/hr/doctype/shift_request/shift_request.py:41\n'
    '#: hrms/public/js/shift.js:7 hrms/hr/page/roster.vue:12\n'
    'msgctxt "Roster"\n'
    'msgid "Shift "\n"Request"\nmsgstr ""\n\n'
    'msgid "Shift Swap"\nmsgstr ""\n'
)


def _repo(root: Path) -> Path:
    repo = root / "repo"
    (repo / "demoapp" / "translations").mkdir(parents=True)
    (repo / "demoapp" / "modules.txt").write_text("Demo\n", encoding="utf-8")
    (repo / "demoapp" / "translations" / "ar.csv").write_text("", encoding="utf-8")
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


class CheckTranslationsJsonListsEachAbsentLibraryStringWithItsContextAndSource(unittest.TestCase):

    def test_each_absent_row_carries_english_app_context_and_source(self):
        with tempfile.TemporaryDirectory() as raw:
            out = io.StringIO()
            with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(_bench(Path(raw)))}), \
                    contextlib.redirect_stdout(out):
                code = frappe_pipes.run_check_translations(
                    root=str(_repo(Path(raw))), lang="ar", as_json=True)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["library_gap_absent"], [
                {"english": "Shift Request", "app": "hrms", "context": ["Roster"],
                 "source": ["hrms/hr/doctype/shift_request/shift_request.py:41",
                            "hrms/public/js/shift.js:7", "hrms/hr/page/roster.vue:12"]},
                {"english": "Shift Swap", "app": "hrms", "context": [], "source": []},
            ])
            self.assertEqual(payload["library_gap_absent_count"], 2)
            self.assertEqual(payload["passed"], True)
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
