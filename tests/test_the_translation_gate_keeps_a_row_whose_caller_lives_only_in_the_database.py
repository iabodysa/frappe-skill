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
    "fields": [{"fieldname": "city", "fieldtype": "Data", "label": "City"}],
}

ROWS = ("Leave Slip", "City", "Employee Signature", "Retired Wording")


def _repo(root: Path, callers: list[str] | None) -> Path:
    repo = root / "repo"
    doctype = repo / "demoapp" / "demo" / "doctype" / "leave_slip"
    doctype.mkdir(parents=True)
    (doctype / "leave_slip.json").write_text(json.dumps(DOCTYPE), encoding="utf-8")
    (repo / "demoapp" / "modules.txt").write_text("Demo\n", encoding="utf-8")
    translations = repo / "demoapp" / "translations"
    translations.mkdir()
    (translations / "ar.csv").write_text(
        "".join(f"{source},AR-{index}\n" for index, source in enumerate(ROWS)), encoding="utf-8")
    if callers is not None:
        lines = ["fmt:jsonl|keys:key,caller"] + [
            json.dumps({"key": key, "caller": "Print Format:html"}) for key in callers]
        (translations / "ar.db-callers.jsonl").write_text("\n".join(lines) + "\n",
                                                          encoding="utf-8")
    return repo


def _bench(root: Path) -> Path:
    bench = root / "bench"
    (bench / "sites").mkdir(parents=True)
    (bench / "sites" / "apps.txt").write_text("frappe\ndemoapp\n", encoding="utf-8")
    (bench / "apps" / "frappe" / "frappe" / "locale").mkdir(parents=True)
    (bench / "apps" / "demoapp" / "demoapp").mkdir(parents=True)
    return bench


def _gate(repo: Path, bench: Path) -> tuple[int, dict]:
    out = io.StringIO()
    with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)}), \
            contextlib.redirect_stdout(out):
        code = frappe_pipes.run_check_translations(root=str(repo), lang="ar", as_json=True)
    return code, json.loads(out.getvalue())


class TheTranslationGateKeepsARowWhoseCallerLivesOnlyInTheDatabase(unittest.TestCase):

    def test_a_listed_database_caller_is_not_stale_and_an_unlisted_unused_row_still_is(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), ["Employee Signature", "Never In The Catalogue"])
            code, payload = _gate(repo, _bench(Path(raw)))
            self.assertEqual(payload["stale"], ["Retired Wording"])
            self.assertEqual(payload["db_caller_excused"], ["Employee Signature"])
            self.assertEqual(payload["db_caller_count"], 2)
            self.assertEqual(code, 1)

    def test_without_the_list_every_unused_row_is_stale_and_zero_callers_are_consumed(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), None)
            code, payload = _gate(repo, _bench(Path(raw)))
            self.assertEqual(payload["stale"], ["Employee Signature", "Retired Wording"])
            self.assertEqual(payload["db_caller_count"], 0)
            self.assertEqual(code, 1)

    def test_a_list_row_without_a_key_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = _repo(Path(raw), [])
            listed = repo / "demoapp" / "translations" / "ar.db-callers.jsonl"
            listed.write_text('{"caller": "Print Format:html"}\n', encoding="utf-8")
            with self.assertRaises(SystemExit) as refused:
                _gate(repo, _bench(Path(raw)))
            self.assertIn("ar.db-callers.jsonl:1", str(refused.exception))


if __name__ == "__main__":
    unittest.main()
