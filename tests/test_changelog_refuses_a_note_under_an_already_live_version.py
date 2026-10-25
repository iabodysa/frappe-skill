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


def build_checkout(base: Path, app: str, version: str) -> Path:
    (base / ".ctl.toml").write_text(f'[project]\napp = "{app}"\n', encoding="utf-8")
    package = base / app
    (package / "translations").mkdir(parents=True)
    (package / "modules.txt").write_text(f"{app.capitalize()}\n", encoding="utf-8")
    (package / "__init__.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    return package


def _git(checkout: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=checkout, capture_output=True, check=True)


class ChangelogRefusesANoteUnderAnAlreadyLiveVersion(unittest.TestCase):

    def test_folding_into_a_tagged_older_version_is_refused(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "stale-checkout"
            checkout.mkdir()
            _git(checkout, "init", "-q", ".")
            _git(checkout, "config", "user.email", "test@example.com")
            _git(checkout, "config", "user.name", "Test")
            build_checkout(checkout, "demoapp", "0.3.0")
            (checkout / "README.md").write_text("x\n", encoding="utf-8")
            _git(checkout, "add", ".")
            _git(checkout, "commit", "-q", "-m", "init")
            _git(checkout, "tag", "v0.2.31")

            with self.assertRaises(SystemExit) as caught:
                run_changelog(root=checkout, version="0.2.31", summary=SUMMARY, bullets=["late note"])
            message = str(caught.exception)
            self.assertIn("0.2.31", message)
            self.assertIn("0.3.0", message)

    def test_folding_into_the_current_untagged_version_is_still_allowed(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "live-checkout"
            checkout.mkdir()
            _git(checkout, "init", "-q", ".")
            build_checkout(checkout, "demoapp", "0.3.0")

            result = run_changelog(root=checkout, version="0.3.0", summary=SUMMARY,
                                   bullets=["still unreleased"])
            self.assertTrue(result.file.is_file())

    def test_folding_into_a_version_ahead_of_current_is_still_allowed(self):
        with tempfile.TemporaryDirectory() as scratch:
            checkout = Path(scratch) / "future-checkout"
            checkout.mkdir()
            _git(checkout, "init", "-q", ".")
            build_checkout(checkout, "demoapp", "0.3.0")

            result = run_changelog(root=checkout, version="0.4.0", summary=SUMMARY,
                                   bullets=["planned ahead"])
            self.assertTrue(result.file.is_file())


if __name__ == "__main__":
    unittest.main()
