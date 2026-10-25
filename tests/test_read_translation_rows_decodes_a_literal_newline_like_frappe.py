# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

from ctlkit import translate

ROW = 'line one\\nline two,line one\\nline two translated\n'


class ReadTranslationRowsDecodesALiteralNewlineLikeFrappe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ar.csv"
        self.path.write_text(ROW, encoding="utf-8")

    def test_key_matches_what_frappe_get_translation_dict_from_file_would_key_it_as(self):
        existing = set(translate.read_translation_csv(self.path))
        self.assertIn("line one\nline two", existing)
        self.assertNotIn("line one\\nline two", existing)


if __name__ == "__main__":
    unittest.main()
