# Copyright (c) 2026, iabodysa

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
translate = importlib.import_module("ctlkit.translate")
config_module = importlib.import_module("ctlkit.config")

LIBRARY_POT = (
    'msgid ""\nmsgstr "Language: ar\\n"\n\n'
    '#: lib/doctype/note/note.py:9\n'
    'msgid "Learn more "\nmsgstr ""\n\n'
    '#: lib/public/js/note.js:3\n'
    'msgid "Open desk "\nmsgstr ""\n'
)


def _fixture(root: Path) -> tuple[Path, Path]:
    bench = root / "bench"
    (bench / "sites").mkdir(parents=True)
    (bench / "sites" / "apps.txt").write_text("lib\ndemoapp\n", encoding="utf-8")
    locale = bench / "apps" / "lib" / "lib" / "locale"
    locale.mkdir(parents=True)
    (locale / "main.pot").write_text(LIBRARY_POT, encoding="utf-8")
    package = bench / "apps" / "demoapp" / "demoapp"
    (package / "translations").mkdir(parents=True)
    csv_file = package / "translations" / "ar.csv"
    csv_file.write_text(
        "Learn more,اعرف المزيد\n"
        "Open desk,افتح\n"
        "Retired Wording,كلمة\n", encoding="utf-8")
    return bench, package


class TheTranslationGateKeepsTheTrimmedRowOfAPaddedLibraryStringOnlyWhereTheRuntimeStrips(
        unittest.TestCase):

    def test_scan_keeps_the_trimmed_row_of_a_python_padded_string_and_reports_the_js_padded_one(self):
        with tempfile.TemporaryDirectory() as raw:
            bench, package = _fixture(Path(raw))
            state = Path(raw) / "state"
            config = config_module.ProjectConfig(
                root=package.parent, app="demoapp", app_path=package.parent,
                package_path=package, scan_roots=[package], lang="ar",
                translation_file=package / "translations" / "ar.csv",
                state_dir=state, todo_file=state / "todo.md", state_file=state / "state.md")
            with mock.patch.dict(os.environ, {"FRAPPE_BENCH_ROOT": str(bench)}):
                result = translate.scan(config, [])
            self.assertEqual(result.stale, ["Open desk", "Retired Wording"])
            self.assertEqual(result.overrides, ["Learn more"])
            self.assertEqual(result.missing, [])


if __name__ == "__main__":
    unittest.main()
