# Copyright (c) 2026, iabodysa

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate

DATA = Path(arabic_gate.default_data())
ROWS = [
    {"source": "Leave Balance Ledger", "context": "", "app": "hrms", "surface": "report_name",
     "current_ar": "", "supplier": "none", "fix_in": "afmco_csv", "skip": "", "where": ["Report:Leave Ledger"]},
    {"source": "Attendance", "context": "Employee", "app": "hrms", "surface": "data_label",
     "current_ar": "الحضور", "supplier": "hrms", "fix_in": "afmco_csv", "skip": "",
     "where": ["DocType:Employee"]},
    {"source": "<redacted-email>", "context": "", "app": "site", "surface": "workspace_title",
     "current_ar": "", "supplier": "skipped", "fix_in": "skip", "skip": "personal_name", "where": []},
]


def pipe(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), *args],
                          capture_output=True, text=True, check=False)


@unittest.skipUnless((DATA / "patterns.tsv").exists(), "gate data directory absent")
class ArabicLintReadsAVisibleStringsPopulation(unittest.TestCase):

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.root = Path(self.scratch.name)
        self.strings = self.root / "strings.jsonl"
        self.strings.write_text("".join(json.dumps(r) + "\n" for r in ROWS), encoding="utf-8")

    def tearDown(self):
        self.scratch.cleanup()

    def test_lint_blocks_the_english_a_staff_member_meets_and_skips_a_personal_name(self):
        run = pipe("arabic-lint", "--root", str(self.root), "--strings", str(self.strings), "--data", str(DATA))
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn(f"strings:{self.strings} rows=3 linted=2 skipped=1", run.stdout)
        self.assertIn("untranslated_en|Leave Balance Ledger", run.stdout)
        self.assertNotIn("|Attendance", run.stdout)

    def test_judge_pack_carries_the_population_rows_and_their_surfaces(self):
        pack = self.root / "pack.jsonl"
        run = pipe("arabic-judge-pack", "--root", str(self.root), "--strings", str(self.strings),
                   "--data", str(DATA), "--out", str(pack))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("real:2", run.stdout)
        rows = [json.loads(line) for line in pack.read_text(encoding="utf-8").splitlines()]
        mine = [r for r in rows if r["file"] != "-"]
        self.assertEqual(sorted(r["english"] for r in mine), ["Attendance", "Leave Balance Ledger"])
        self.assertIn(["DocType:Employee"], [r["callers"] for r in mine])


if __name__ == "__main__":
    unittest.main()
