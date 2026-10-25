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

ROWS = ("Leave Slip", "City", "Both", "Matched", "Retired Wording")

PANEL_VUE = '<script setup>\nconst scopes = [{ value: "all", label: __("Both") }];\n</script>\n'

PAYMENTS_JSON = {
    "doctype": "DocType",
    "name": "Bank Transaction Payments",
    "fields": [{"fieldname": "reconciliation_type", "fieldtype": "Select",
                "options": "Matched\nVoucher Created"}],
}


def _repo(root: Path) -> Path:
    repo = root / "repo"
    doctype = repo / "demoapp" / "demo" / "doctype" / "leave_slip"
    doctype.mkdir(parents=True)
    (doctype / "leave_slip.json").write_text(json.dumps(DOCTYPE), encoding="utf-8")
    (repo / "demoapp" / "modules.txt").write_text("Demo\n", encoding="utf-8")
    translations = repo / "demoapp" / "translations"
    translations.mkdir()
    (translations / "ar.csv").write_text(
        "".join(f"{source},AR-{index}\n" for index, source in enumerate(ROWS)), encoding="utf-8")
    return repo


def _bench(root: Path, with_source: bool) -> Path:
    bench = root / "bench"
    (bench / "sites").mkdir(parents=True)
    (bench / "sites" / "apps.txt").write_text("frappe\nerpnext\ndemoapp\n", encoding="utf-8")
    frappe = bench / "apps" / "frappe" / "frappe"
    erpnext = bench / "apps" / "erpnext" / "erpnext"
    (frappe / "locale").mkdir(parents=True)
    (erpnext / "locale").mkdir(parents=True)
    (bench / "apps" / "demoapp" / "demoapp").mkdir(parents=True)
    if with_source:
        panel = frappe / "public" / "js" / "print_format_builder"
        panel.mkdir(parents=True)
        (panel / "SectionPropertiesPanel.vue").write_text(PANEL_VUE, encoding="utf-8")
        payments = erpnext / "accounts" / "doctype" / "bank_transaction_payments"
        payments.mkdir(parents=True)
        (payments / "bank_transaction_payments.json").write_text(
            json.dumps(PAYMENTS_JSON), encoding="utf-8")
    return bench


def _gate(repo: Path, bench: Path) -> tuple[int, dict]:
    out = io.StringIO()
    with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)}), \
            contextlib.redirect_stdout(out):
        code = frappe_pipes.run_check_translations(root=str(repo), lang="ar", as_json=True)
    return code, json.loads(out.getvalue())


class TheTranslationGateKeepsARowWhoseSourceLivesOnlyInInstalledAppCode(unittest.TestCase):

    def test_a_row_rendered_by_installed_app_source_but_absent_from_its_catalogue_is_not_stale(self):
        with tempfile.TemporaryDirectory() as raw:
            code, payload = _gate(_repo(Path(raw)), _bench(Path(raw), with_source=True))
            self.assertEqual(payload["stale"], ["Retired Wording"])
            self.assertEqual(code, 1)

    def test_without_that_source_every_unused_row_is_stale(self):
        with tempfile.TemporaryDirectory() as raw:
            code, payload = _gate(_repo(Path(raw)), _bench(Path(raw), with_source=False))
            self.assertEqual(payload["stale"], ["Both", "Matched", "Retired Wording"])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
