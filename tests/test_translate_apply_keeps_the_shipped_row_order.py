# Copyright (c) 2026, iabodysa

from __future__ import annotations

import difflib
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

from ctlkit import translate

SHIPPED = (
    "Zone,منطقة\n"
    '"Building, Unit",مبنى ووحدة\n'
    "Annex,ملحق\n"
    '"Room","غرفة"\n'
    "Annex,ملحق إضافي\n"
)


class TranslateApplyKeepsShippedOrder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        package = root / "demoapp" / "demoapp"
        package.mkdir(parents=True)
        (package / "modules.txt").write_text("Demo App\n", encoding="utf-8")
        (package / "__init__.py").write_text('__version__ = "0.0.1"\n', encoding="utf-8")
        (package / "api.py").write_text(
            "from frappe import _\n"
            + "".join(f'_("{text}")\n' for text in ("Zone", "Building, Unit", "Annex", "Room", "Corridor")),
            encoding="utf-8",
        )
        self.csv = package / "translations" / "ar.csv"
        self.csv.parent.mkdir()
        self.csv.write_text(SHIPPED, encoding="utf-8", newline="")
        self.root = root / "demoapp"

    def _apply(self, rows: dict[str, str], prune: bool = False):
        return translate.run_translates(lang="ar", root=self.root, apply=True, prune=prune,
                                        supplied_translations=rows)

    def _changed_lines(self) -> list[str]:
        after = self.csv.read_text(encoding="utf-8").splitlines()
        return [line for line in difflib.unified_diff(SHIPPED.splitlines(), after, lineterm="", n=0)
                if line[:1] in "+-" and not line.startswith(("+++", "---"))]

    def test_one_new_row_is_a_one_line_diff(self):
        result = self._apply({"Corridor": "ممر"})
        self.assertEqual(result.added_count, 1)
        self.assertEqual(self._changed_lines(), ["+Corridor,ممر"])

    def test_a_row_for_a_string_already_shipped_writes_nothing(self):
        before = self.csv.stat().st_mtime_ns
        result = self._apply({"Zone": "نطاق"})
        self.assertEqual(result.added_count, 0)
        self.assertEqual(self.csv.read_text(encoding="utf-8"), SHIPPED)
        self.assertEqual(self.csv.stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
