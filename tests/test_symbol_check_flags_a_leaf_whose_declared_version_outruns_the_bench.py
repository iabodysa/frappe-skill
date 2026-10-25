# Copyright (c) 2026, iabodysa

from __future__ import annotations

import importlib
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
symbol_check = importlib.import_module("symbol_check")

LEAF = """---
name: control
product: "frappe"
verified_version: "16.33.0"
---

## paths

frappe/model/naming.py — set_new_name
"""


class ALeafDeclaredAgainstAVersionTheBenchDoesNotCarry(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        product = self.root / "frappe" / "model"
        product.mkdir(parents=True)
        (product / "naming.py").write_text("def set_new_name(doc):\n    return doc\n",
                                           encoding="utf-8")
        self.leaf = self.root / "leaf.md"
        self.leaf.write_text(LEAF, encoding="utf-8")

        def fake_resolve(bench_root, name, version, path):
            target = self.root / path
            return target if target.is_file() else None

        self.original_resolve = symbol_check.resolve
        self.original_installed_version = symbol_check.installed_version
        symbol_check.resolve = fake_resolve
        self.addCleanup(lambda: setattr(symbol_check, "resolve", self.original_resolve))
        self.addCleanup(lambda: setattr(symbol_check, "installed_version",
                                        self.original_installed_version))

    def test_a_major_version_behind_the_declared_release_is_flagged(self) -> None:
        symbol_check.installed_version = lambda bench_root, product: "15.9.2"
        found, seen = symbol_check.check(self.leaf, self.root, self.root)
        self.assertEqual(seen, 1)
        verdicts = [one.verdict for one in found]
        self.assertEqual(verdicts, ["VERSION DRIFT"])
        self.assertIn("15.9.2", found[0].detail)
        self.assertIn("16.33.0", found[0].detail)

    def test_the_same_major_release_is_not_flagged(self) -> None:
        symbol_check.installed_version = lambda bench_root, product: "16.4.0"
        found, seen = symbol_check.check(self.leaf, self.root, self.root)
        self.assertEqual(seen, 1)
        self.assertEqual(found, [])

    def test_an_unresolvable_bench_version_is_not_flagged(self) -> None:
        symbol_check.installed_version = lambda bench_root, product: None
        found, seen = symbol_check.check(self.leaf, self.root, self.root)
        self.assertEqual(seen, 1)
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
