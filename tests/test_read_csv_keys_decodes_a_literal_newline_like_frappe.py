# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

import check_translations

ROW = 'line one\\nline two,line one\\nline two translated\n'


class ReadCsvKeysDecodesALiteralNewlineLikeFrappe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ar.csv"
        self.path.write_text(ROW, encoding="utf-8")

    def test_key_matches_what_frappe_get_translation_dict_from_file_would_key_it_as(self):
        keys = check_translations.read_csv_keys(self.path)
        self.assertIn("line one\nline two", keys)
        self.assertNotIn("line one\\nline two", keys)


if __name__ == "__main__":
    unittest.main()
