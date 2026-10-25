# Copyright (c) 2026, iabodysa

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

from ctlkit import translate

HRMS_PO = (
    'msgid ""\nmsgstr "Language: ar\\n"\n\n'
    'msgid "Shift Request"\nmsgstr ""\n\n'
)


class TranslateApplyRefusesToSilentlySkipALibraryString(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)

        bench = root / "bench"
        (bench / "sites").mkdir(parents=True)
        (bench / "sites" / "apps.txt").write_text("frappe\ndemoapp\nhrms\n", encoding="utf-8")
        (bench / "apps" / "frappe" / "frappe" / "locale").mkdir(parents=True)
        hrms_locale = bench / "apps" / "hrms" / "hrms" / "locale"
        hrms_locale.mkdir(parents=True)
        (hrms_locale / "ar.po").write_text(HRMS_PO, encoding="utf-8")

        package = bench / "apps" / "demoapp" / "demoapp"
        package.mkdir(parents=True)
        (package / "modules.txt").write_text("Demo\n", encoding="utf-8")
        (package / "translations").mkdir()
        self.csv = package / "translations" / "ar.csv"
        self.csv.write_text("", encoding="utf-8", newline="")
        self.root = bench / "apps" / "demoapp"

        self.env = mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def _apply(self, **kwargs):
        return translate.run_translates(
            lang="ar", root=self.root, apply=True,
            supplied_translations={"Shift Request": "طلب إجازة"}, **kwargs)

    def test_a_supplied_library_translation_is_reported_not_vanished(self):
        result = self._apply()
        self.assertEqual(result.added_count, 0,
                         "a library string must not be silently absorbed into this app's CSV")
        self.assertEqual(self.csv.read_text(encoding="utf-8"), "")
        self.assertEqual(result.library_skipped, ["Shift Request"])
        self.assertTrue(result.errors, "a skipped library string must be reported, not dropped quietly")
        self.assertTrue(any("Shift Request" in e for e in result.errors))

    def test_allow_skip_proceeds_without_an_error(self):
        result = self._apply(allow_skip=True)
        self.assertEqual(result.library_skipped, ["Shift Request"])
        self.assertEqual(result.errors, [])


if __name__ == "__main__":
    unittest.main()
