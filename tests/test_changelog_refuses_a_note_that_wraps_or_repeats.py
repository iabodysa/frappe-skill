# Copyright (c) 2026, iabodysa

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from ctlkit.changelog import run_changelog

WRAPS_ON_A_PHONE = "fix: unpaid leave shows under its own contract year"
TWO_CLAUSES = "fix: hold is a setting and covers payments"
FITS_ONE_LINE = "fix: unpaid leave shows in its contract year"


def build_checkout(base: Path) -> None:
    subprocess.run(["git", "init", "-q", "."], cwd=base, capture_output=True)
    (base / ".ctl.toml").write_text('[project]\napp = "demoapp"\n', encoding="utf-8")
    (base / "demoapp" / "translations").mkdir(parents=True)
    (base / "demoapp" / "modules.txt").write_text("Demoapp\n", encoding="utf-8")


class ChangelogRefusesANoteThatWrapsOrRepeats(unittest.TestCase):

    def run_in_checkout(self, *calls):
        with tempfile.TemporaryDirectory() as scratch:
            build_checkout(Path(scratch))
            results = [run_changelog(root=scratch, version=v, summary=s, bullets=b) for v, s, b in calls]
            return results[-1].file.read_text(encoding="utf-8")

    def test_a_note_longer_than_one_phone_line_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_in_checkout(("0.2.41", WRAPS_ON_A_PHONE, [WRAPS_ON_A_PHONE]))
        self.assertIn("one phone line", str(caught.exception))

    def test_a_note_with_two_clauses_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_in_checkout(("0.2.41", TWO_CLAUSES, [TWO_CLAUSES]))
        self.assertIn("more than one clause", str(caught.exception))

    def test_a_note_already_shown_in_an_earlier_version_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_in_checkout(("0.2.41", FITS_ONE_LINE, [FITS_ONE_LINE]),
                                 ("0.2.42", FITS_ONE_LINE, [FITS_ONE_LINE]))
        self.assertIn("already shown", str(caught.exception))

    def test_a_summary_equal_to_its_bullet_shows_once(self):
        text = self.run_in_checkout(("0.2.41", FITS_ONE_LINE, [FITS_ONE_LINE]))
        self.assertEqual(text.count(FITS_ONE_LINE), 1)

    def test_a_summary_only_note_survives_a_later_fold(self):
        text = self.run_in_checkout(("0.2.41", FITS_ONE_LINE, []),
                                    ("0.2.41", FITS_ONE_LINE, ["fix: leave table shows the year"]))
        self.assertIn(f"- {FITS_ONE_LINE}", text)
        self.assertIn("- fix: leave table shows the year", text)


if __name__ == "__main__":
    unittest.main()
