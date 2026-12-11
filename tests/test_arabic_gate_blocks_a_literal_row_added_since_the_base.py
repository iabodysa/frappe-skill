# Copyright (c) 2026, iabodysa

from __future__ import annotations

import importlib.util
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
NATIVE = "\u0644\u0627 \u064a\u0637\u0644\u0639 \u0639\u0644\u064a\u0647 \u0625\u0644\u0627 \u0627\u0644\u0645\u0648\u0638\u0641."
LITERAL = "\u064a\u0637\u0644\u0639 \u0639\u0644\u064a\u0647 \u0627\u0644\u0645\u0648\u0638\u0641 \u0641\u0642\u0637."


def _git(checkout: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=checkout, capture_output=True, check=True)


def build_app(checkout: Path, rows: list[str]) -> None:
    (checkout / ".ctl.toml").write_text('[project]\napp = "demoapp"\nlanguage = "ar"\n', encoding="utf-8")
    package = checkout / "demoapp"
    (package / "translations").mkdir(parents=True, exist_ok=True)
    (package / "modules.txt").write_text("Demoapp\n", encoding="utf-8")
    (package / "translations" / "ar.csv").write_text("".join(r + "\n" for r in rows), encoding="utf-8")


def lint(checkout: Path, base: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), "arabic-lint", "--root", str(checkout),
                           "--base", base, "--app-rules", str(checkout / "none")],
                          capture_output=True, text=True, check=False)


@unittest.skipUnless((DATA / "patterns.tsv").exists(), "gate data directory absent")
class ArabicGateBlocksALiteralRowAddedSinceTheBase(unittest.TestCase):

    def test_every_seeded_fixture_and_the_reasonless_whitelist_probe_are_caught(self):
        cfg = arabic_gate.load_patterns(DATA / "patterns.tsv")
        caught, total, missed = arabic_gate.run_controls(cfg, DATA, None, {})
        self.assertEqual(missed, [])
        self.assertEqual(caught, total)
        self.assertGreater(total, 10)

    def test_a_whitelist_entry_without_a_reason_is_refused(self):
        with self.assertRaises(arabic_gate.GateError):
            arabic_gate.whitelist_rows([{"rule": "*", "match_kind": "value", "match": "x", "reason": " "}], "probe")

    def test_a_row_added_after_the_base_with_a_final_restrictor_blocks_and_a_native_row_passes(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "app"
            checkout.mkdir()
            _git(checkout, "init", "-q", ".")
            _git(checkout, "config", "user.email", "test@example.com")
            _git(checkout, "config", "user.name", "Test")
            build_app(checkout, [f"Old row,{LITERAL},"])
            _git(checkout, "add", ".")
            _git(checkout, "commit", "-q", "-m", "base")

            build_app(checkout, [f"Old row,{LITERAL},", f"Only the employee sees this.,{NATIVE},"])
            clean = lint(checkout, "HEAD")
            self.assertEqual(clean.returncode, 0, clean.stdout)
            self.assertIn("csv_changed=1", clean.stdout)

            build_app(checkout, [f"Old row,{LITERAL},", f"Only the employee sees this.,{LITERAL},"])
            blocked = lint(checkout, "HEAD")
            self.assertEqual(blocked.returncode, 1, blocked.stdout)
            self.assertIn("|faqat_final|", blocked.stdout)
            self.assertIn("ar.csv:2|", blocked.stdout)


def pipes(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), *args], capture_output=True, text=True, check=False)


@unittest.skipUnless((DATA / "judge-controls.tsv").exists(), "gate data directory absent")
class ArabicJudgeVerdictBlocksANonNativeRowAndFailsAJudgeThatMissesAControl(unittest.TestCase):

    def test_native_real_rows_pass_a_literal_real_row_blocks_and_a_missed_control_fails(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "app"
            checkout.mkdir()
            _git(checkout, "init", "-q", ".")
            _git(checkout, "config", "user.email", "test@example.com")
            _git(checkout, "config", "user.name", "Test")
            build_app(checkout, ["Old row,x,"])
            _git(checkout, "add", ".")
            _git(checkout, "commit", "-q", "-m", "base")
            build_app(checkout, ["Old row,x,", f"Only the employee sees this.,{NATIVE},"])
            pack = Path(scratch) / "pack.jsonl"
            made = pipes("arabic-judge-pack", "--root", str(checkout), "--base", "HEAD", "--out", str(pack))
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            rows = [json.loads(l) for l in pack.read_text(encoding="utf-8").splitlines()]
            expect = json.loads(Path(f"{pack}.controls.json").read_text(encoding="utf-8"))["ids"]
            real = [r["id"] for r in rows if r["id"] not in expect]
            self.assertEqual(len(real), 1)

            def judged(real_verdict: str, control_override: str | None = None) -> int:
                lines = [{"id": cid, "verdict": control_override if control_override and v != "native" else v}
                         for cid, v in expect.items()]
                lines += [{"id": rid, "verdict": real_verdict} for rid in real]
                verdicts = Path(scratch) / "verdicts.jsonl"
                verdicts.write_text("".join(json.dumps(l) + "\n" for l in lines), encoding="utf-8")
                return pipes("arabic-judge-verdict", "--pack", str(pack), "--verdicts", str(verdicts)).returncode

            self.assertEqual(judged("native"), 0)
            self.assertEqual(judged("literal"), 1)
            self.assertEqual(judged("native", control_override="native"), 2)

    def test_a_missing_verdicts_file_fails_the_gate_with_exit_2_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as scratch:
            pack = Path(scratch) / "pack.jsonl"
            pack.write_text(json.dumps({"id": "a1", "arabic": NATIVE}) + "\n", encoding="utf-8")
            Path(f"{pack}.controls.json").write_text(json.dumps({"ids": {}}), encoding="utf-8")
            result = pipes("arabic-judge-verdict", "--pack", str(pack), "--verdicts", str(Path(scratch) / "absent.jsonl"))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("verdicts missing", result.stdout)
            self.assertNotIn("Traceback", result.stderr)


@unittest.skipUnless(importlib.util.find_spec("playwright") and (DATA / "dir-fixtures").exists(),
                     "playwright or direction fixtures absent")
class DirCheckCatchesEveryDirectionDefectOnItsControlPages(unittest.TestCase):

    def test_the_bad_pages_fail_each_check_and_the_good_pages_pass(self):
        run = subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), "dir-check"],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("control:15/15 caught", run.stdout)


if __name__ == "__main__":
    unittest.main()
