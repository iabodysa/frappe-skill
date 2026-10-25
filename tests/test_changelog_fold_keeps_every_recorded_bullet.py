# Copyright (c) 2026, iabodysa

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from ctlkit.changelog import run_changelog

SUMMARY = "The upgrade runbook states the cutover is deferred"


def build_checkout(base: Path, app: str) -> Path:
    (base / ".ctl.toml").write_text(f'[project]\napp = "{app}"\n', encoding="utf-8")
    package = base / app
    (package / "translations").mkdir(parents=True)
    (package / "modules.txt").write_text(f"{app.capitalize()}\n", encoding="utf-8")
    return package


class ChangelogFoldKeepsEveryRecordedBullet(unittest.TestCase):

    def test_a_second_call_for_the_same_version_keeps_the_first_calls_bullets(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "fold-checkout"
            checkout.mkdir()
            subprocess.run(["git", "init", "-q", "."], cwd=checkout, capture_output=True)
            build_checkout(checkout, "demoapp")

            first = run_changelog(root=checkout, version="0.2.31", summary=SUMMARY,
                                  bullets=["Fixed the login redirect", "Closed the stale session bug"])
            self.assertEqual(first.lines_in, 2)
            self.assertEqual(first.lines_out, 2)

            second = run_changelog(root=checkout, version="0.2.31", summary=SUMMARY,
                                   bullets=["Patched the export timeout"])

            text = first.file.read_text(encoding="utf-8")
            self.assertIn("Fixed the login redirect", text,
                          "a second fold dropped a bullet the first call had already written")
            self.assertIn("Closed the stale session bug", text)
            self.assertIn("Patched the export timeout", text)
            self.assertEqual(second.lines_in, 3)
            self.assertEqual(second.lines_out, 3)

    def test_repeating_the_same_bullet_does_not_duplicate_it(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "fold-checkout"
            checkout.mkdir()
            subprocess.run(["git", "init", "-q", "."], cwd=checkout, capture_output=True)
            build_checkout(checkout, "demoapp")

            run_changelog(root=checkout, version="0.2.31", summary=SUMMARY,
                          bullets=["Fixed the login redirect"])
            result = run_changelog(root=checkout, version="0.2.31", summary=SUMMARY,
                                   bullets=["Fixed the login redirect"])

            text = result.file.read_text(encoding="utf-8")
            self.assertEqual(text.count("Fixed the login redirect"), 1)


if __name__ == "__main__":
    unittest.main()
