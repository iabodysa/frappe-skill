# Copyright (c) 2026, iabodysa

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate

DATA = Path(arabic_gate.default_data())
APP = DATA / "afmco"


def pipe(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), *args],
                          capture_output=True, text=True, check=False)


@unittest.skipUnless((APP / arabic_gate.REGISTER).exists(), "saudi register absent")
class ArabicGateAttachesTheSaudiRegisterRowToAJudgedString(unittest.TestCase):

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.root = Path(self.scratch.name)
        register = {r["idea_en"]: r for r in arabic_gate.load_register(APP)}
        self.sign_in = register["sign in"]
        rows = [{"source": "Sign in to the employee portal", "context": "Login page",
                 "current_ar": self.sign_in["ar_common"]},
                {"source": "Quarterly figures", "context": "", "current_ar": self.sign_in["ar_common"]}]
        self.strings = self.root / "strings.jsonl"
        self.strings.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        self.pack = self.root / "pack.jsonl"
        self.run_pack = pipe("arabic-judge-pack", "--root", str(self.root), "--strings", str(self.strings),
                             "--data", str(DATA), "--app-rules", str(APP), "--out", str(self.pack))
        self.rows = [json.loads(l) for l in self.pack.read_text(encoding="utf-8").splitlines()] if self.pack.exists() else []

    def tearDown(self):
        self.scratch.cleanup()

    def test_a_sentence_carrying_a_register_phrase_gets_the_register_entry(self):
        self.assertEqual(self.run_pack.returncode, 0, self.run_pack.stdout + self.run_pack.stderr)
        row = next(r for r in self.rows if r["english"] == "Sign in to the employee portal")
        entries = {e["idea"]: e for e in row["register"]}
        self.assertIn("sign in", entries)
        self.assertEqual(entries["sign in"]["benchmark"], self.sign_in["benchmark"])
        self.assertLessEqual(len(row["register"]), arabic_gate.REGISTER_ATTACH)
        self.assertIn("attached_rows:", self.run_pack.stdout)

    def test_a_string_with_no_register_phrase_carries_no_register_key(self):
        row = next(r for r in self.rows if r["english"] == "Quarterly figures")
        self.assertNotIn("register", row)

    def test_a_seeded_control_carries_the_register_key_like_a_real_row(self):
        controls = [r for r in self.rows if r["file"] == "-" and r["english"] == "Forgot Password?"]
        self.assertTrue(controls)
        self.assertTrue(all(r["register"][0]["idea"] == "password recovery" for r in controls))
        self.assertTrue(all(r["register"][0]["benchmark"] == "no" for r in controls))


if __name__ == "__main__":
    unittest.main()
