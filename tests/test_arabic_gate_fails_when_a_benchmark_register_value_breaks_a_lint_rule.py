# Copyright (c) 2026, iabodysa

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate

DATA = Path(arabic_gate.default_data())
APP = DATA / "afmco"


def register_controls(app_dir: Path) -> tuple[int, list[str]]:
    cfg = arabic_gate.load_patterns(DATA / "patterns.tsv")
    app_cfg, glossary, _ = arabic_gate.load_app_rules(app_dir)
    _, _, missed = arabic_gate.run_controls(cfg, DATA, app_cfg, glossary)
    grounded = sum(1 for r in app_cfg["register"] if r["benchmark"] in arabic_gate.REGISTER_GROUND)
    return grounded, [m for m in missed if m.startswith("register:")]


@unittest.skipUnless((APP / arabic_gate.REGISTER).exists(), "saudi register absent")
class ArabicGateFailsWhenABenchmarkRegisterValueBreaksALintRule(unittest.TestCase):

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.app = Path(self.scratch.name) / "afmco"
        shutil.copytree(APP, self.app)

    def tearDown(self):
        self.scratch.cleanup()

    def test_the_shipped_register_passes_every_grounded_row(self):
        grounded, missed = register_controls(APP)
        self.assertGreater(grounded, 0)
        self.assertEqual(missed, [])

    def test_a_hard_row_whose_value_carries_a_calque_and_leaves_the_glossary_fails(self):
        bad = next(r["value"] for r in arabic_gate.read_tsv(DATA / "fixtures.tsv")
                   if r["rule"] == "faqat_final" and r["expect"] == "hit")
        path = self.app / arabic_gate.REGISTER
        lines = path.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            fields = line.split("\t")
            if fields[0] == "sign in":
                fields[1] = bad
                lines[i] = "\t".join(fields)
        path.write_text("\n".join(lines), encoding="utf-8")
        _, missed = register_controls(self.app)
        self.assertEqual(len(missed), 1, missed)
        self.assertTrue(missed[0].startswith("register:sign in:"), missed)
        self.assertIn("faqat_final", missed[0])
        self.assertIn("glossary:sign in", missed[0])


if __name__ == "__main__":
    unittest.main()
