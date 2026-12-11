# Copyright (c) 2026, iabodysa

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PIPE = Path(__file__).resolve().parents[1] / "tools" / "frappe-pipes"
SETTINGS = "demoapp/demoapp/doctype/demo_settings/demo_settings.json"
REMOVAL = "settings_field:Demo Settings.enabled"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=repo,
                          capture_output=True, text=True, check=True).stdout.strip()


def _commit(repo: Path, fields: list[str]) -> str:
    target = repo / SETTINGS
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"doctype": "DocType", "name": "Demo Settings", "issingle": 1,
                                  "fields": [{"fieldname": f, "fieldtype": "Check"} for f in fields]}))
    (repo / "demoapp" / "hooks.py").write_text('app_name = "demoapp"\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "x")
    return _git(repo, "rev-parse", "HEAD")


def _gate(repo: Path, base: str, evidence: Path | None = None) -> subprocess.CompletedProcess:
    argv = [sys.executable, str(PIPE), "removals", "--root", str(repo), "--base", base]
    if evidence:
        argv += ["--evidence", str(evidence)]
    return subprocess.run(argv, capture_output=True, text=True, check=False)


class RemovalsGate(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        _git(self.repo, "init", "-q")
        self.base = _commit(self.repo, ["enabled", "send_paid"])
        _commit(self.repo, ["send_paid"])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _evidence(self, check: str, result: str) -> Path:
        path = self.repo.parent / f"{self.repo.name}.evidence"
        path.write_text(f"fmt:k:v\nremoval:{REMOVAL} | consumer_check:{check} | result:{result}\n")
        self.addCleanup(path.unlink)
        return path

    def test_a_dropped_settings_field_without_evidence_blocks_with_exit_2(self) -> None:
        run = _gate(self.repo, self.base)
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertIn(f"removal:{REMOVAL} | class:settings_field", run.stdout)
        self.assertIn("evidence:missing", run.stdout)

    def test_a_prod_read_with_result_none_clears_the_removal(self) -> None:
        run = _gate(self.repo, self.base, self._evidence("prod tabServer Script read-only", "none"))
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertIn("verdict:PASS", run.stdout)

    def test_an_app_grep_is_not_a_prod_consumer_read(self) -> None:
        run = _gate(self.repo, self.base, self._evidence("app grep", "none"))
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("evidence:consumer_check_not_prod", run.stdout)

    def test_a_section_tagged_evidence_line_still_counts(self) -> None:
        path = self._evidence("prod tabServer Script read-only", "none")
        path.write_text(path.read_text().replace("\nremoval:", "\nEVIDENCE|removal:"))
        self.assertIn("EVIDENCE|removal:", path.read_text())
        run = _gate(self.repo, self.base, path)
        self.assertEqual(run.returncode, 0, run.stdout)

    def test_unaffected_clears_only_a_hidden_field_not_a_dropped_one(self) -> None:
        run = _gate(self.repo, self.base, self._evidence("prod tabPrint Format read-only", "unaffected:print reads the stored value"))
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("evidence:unaffected_needs_hidden:", run.stdout)

    def test_a_found_consumer_blocks(self) -> None:
        run = _gate(self.repo, self.base, self._evidence("prod tabServer Script", "found:Server Script x"))
        self.assertEqual(run.returncode, 2, run.stdout)

    def test_a_range_without_removals_prints_removals_0(self) -> None:
        run = _gate(self.repo, "HEAD")
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertTrue(run.stdout.startswith("removals:0 "), run.stdout)

    def test_an_unknown_base_is_a_broken_gate(self) -> None:
        self.assertEqual(_gate(self.repo, "no-such-ref").returncode, 3)


if __name__ == "__main__":
    unittest.main()
