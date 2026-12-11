# Copyright (c) 2026, iabodysa

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))

import site_desk
import site_desk_probe

PLANTED = site_desk.PLANTED
KNOWN = site_desk.KNOWN


def row(src: str, status: str, surfaces=("workspace_link",)) -> dict:
    return {"src": src, "status": status, "surfaces": list(surfaces), "where": ["Workspace:Payroll"]}


def probe_result(rows: list[dict], reads: list[dict] | None = None, dict_size: int = 10) -> dict:
    return {"rows": rows, "role_reads": reads or [], "dict_size": dict_size, "errors": [], "db_writes": 0}


def controls(planted: str = "missing", known: str = "ok") -> list[dict]:
    return [row(PLANTED, planted, ["control"]), row(KNOWN, known, ["control"])]


def verdict_of(result: dict, max_missing: int = 0, max_unreadable: int = 0) -> dict:
    return site_desk.evaluate(result, planted=PLANTED, known=KNOWN,
                              max_missing=max_missing, max_unreadable=max_unreadable)


class TheGateCountsWhatTheDeskWouldShowInEnglish(unittest.TestCase):
    def test_a_string_with_no_key_or_an_unchanged_value_is_missing_and_the_planted_control_is_not_counted(self):
        verdict = verdict_of(probe_result(controls() + [
            row("Total Declaration Submitted", "missing"),
            row("Payroll", "same"),
            row("Salary Slip", "ok"),
        ]))
        self.assertEqual(verdict["verdict"], "FAIL")
        self.assertEqual(verdict["control"], "2/2")
        self.assertEqual(sorted(r["src"] for r in verdict["missing"]), ["Payroll", "Total Declaration Submitted"])
        self.assertEqual(verdict["strings"], 3)

    def test_the_limit_admits_the_counted_strings(self):
        verdict = verdict_of(probe_result(controls() + [row("Total Declaration Submitted", "missing")]), max_missing=1)
        self.assertEqual(verdict["verdict"], "PASS")

    def test_a_role_that_cannot_read_a_card_source_fails_the_gate(self):
        reads = [{"role": "Payroll User", "kind": "Number Card", "name": "Total Declaration Submitted",
                  "source": "Employee Tax Exemption Declaration", "rule": "doctype_read", "read": False}]
        verdict = verdict_of(probe_result(controls() + [row("Salary Slip", "ok")], reads))
        self.assertEqual(verdict["verdict"], "FAIL")
        self.assertEqual(len(verdict["refused"]), 1)


class TheGateBreaksRatherThanPassOnAnEmptyRead(unittest.TestCase):
    def test_an_empty_translation_dict_misses_the_known_control_and_breaks(self):
        verdict = verdict_of(probe_result(controls(known="missing") + [row("Salary Slip", "missing")], dict_size=0))
        self.assertEqual(verdict["verdict"], "BROKEN")
        self.assertIn(f"known:{KNOWN}:missing", verdict["control_missed"])

    def test_a_planted_string_that_resolves_breaks_the_gate(self):
        verdict = verdict_of(probe_result(controls(planted="ok") + [row("Salary Slip", "ok")]))
        self.assertEqual(verdict["verdict"], "BROKEN")

    def test_zero_consumed_desk_strings_breaks_the_gate(self):
        verdict = verdict_of(probe_result(controls()))
        self.assertEqual(verdict["verdict"], "BROKEN")
        self.assertIn("consumed_zero_strings", verdict["broken"])

    def test_a_missing_bench_python_exits_two(self):
        bench = Path(tempfile.mkdtemp())
        run = subprocess.run(
            [sys.executable, str(SUITE / "tools" / "frappe-pipes"), "check-site-desk", "--site", "x.localhost",
             "--lang", "ar", "--role", "HR User"],
            capture_output=True, text=True, check=False, env={**os.environ, "FRAPPE_BENCH_ROOT": str(bench)},
        )
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertTrue(run.stdout.startswith("verdict:BROKEN"), run.stdout)


class TheProbeKeysAStringTheWayTheDeskLooksItUp(unittest.TestCase):
    def test_a_header_block_is_keyed_by_its_escaped_text(self):
        text = '<span class="h4"><b>Reports &amp; Masters</b></span>'
        self.assertEqual(site_desk_probe.header_key(text), "Reports &amp; Masters")
        blocks = '[{"type":"header","data":{"text":"<b>Masters</b>"}},{"type":"spacer","data":{}}]'
        self.assertEqual(site_desk_probe.content_strings(blocks), [("Masters", "workspace_header")])

    def test_classify_reads_a_key_its_value_and_an_arabic_source(self):
        translations = {"Salary Slip": "x", "Payroll": "Payroll"}
        self.assertEqual(site_desk_probe.classify("Salary Slip", translations), "ok")
        self.assertEqual(site_desk_probe.classify("Payroll", translations), "same")
        self.assertEqual(site_desk_probe.classify(PLANTED, translations), "missing")
        self.assertEqual(site_desk_probe.classify("راتب", translations), "native")

    def test_a_string_with_no_letter_is_skipped_and_counted(self):
        population = site_desk_probe.Population()
        population.add("0-30", "report_name", "Report:x")
        population.add("Payroll", "workspace_title", "Workspace:Payroll")
        population.add("Payroll", "sidebar_title", "Sidebar:Payroll")
        self.assertEqual(population.skipped, 1)
        self.assertEqual(population.strings["Payroll"]["surfaces"], ["workspace_title", "sidebar_title"])


if __name__ == "__main__":
    unittest.main()
