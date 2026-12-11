# Copyright (c) 2026, iabodysa

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate


def build(checkout: Path, rows: list[str]) -> None:
    (checkout / ".ctl.toml").write_text('[project]\napp = "demoapp"\nlanguage = "ar"\n', encoding="utf-8")
    package = checkout / "demoapp"
    (package / "translations").mkdir(parents=True, exist_ok=True)
    (package / "modules.txt").write_text("Demoapp\n", encoding="utf-8")
    (package / "translations" / "ar.csv").write_text("".join(r + "\n" for r in rows), encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"]):
        subprocess.run(["git", *args], cwd=checkout, capture_output=True, check=True)


def lint(checkout: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), "arabic-lint", "--root", str(checkout),
                           "--base", "HEAD", "--app-rules", str(checkout / "none"), "--list", "50"],
                          capture_output=True, text=True, check=False)


class UntrimmedSourceTest(unittest.TestCase):
    def test_a_row_frappe_strips_before_lookup_is_flagged_only_without_its_trimmed_twin(self):
        rows = arabic_gate.csv_rows('"Kept ",a\nKept,a\n"Lost ",b\nLost\\n,c\nCtx,d,"Form "\nPlain,e\n')
        self.assertEqual([row[0] for row in arabic_gate.untrimmed(rows)], ["Lost ", "Lost\\n", "Ctx"])

    def test_an_unchanged_untrimmed_row_blocks_the_push_and_a_twinned_row_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            build(checkout, ["Kept,a", '"Kept ",a', '"Lost ",b'])
            blocked = lint(checkout)
            self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
            self.assertIn("ar.csv:3|untrimmed_source|", blocked.stdout)
            self.assertNotIn("ar.csv:2|", blocked.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            build(checkout, ["Kept,a", '"Kept ",a'])
            clean = lint(checkout)
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            self.assertIn("csv_untrimmed=0", clean.stdout)


if __name__ == "__main__":
    unittest.main()
