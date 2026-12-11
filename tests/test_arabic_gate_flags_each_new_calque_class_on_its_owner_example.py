# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate

DATA = Path(arabic_gate.default_data())
PRESENT = (DATA / "fixtures.tsv").exists()
FIXTURES = arabic_gate.read_tsv(DATA / "fixtures.tsv") if PRESENT else []
CFG = arabic_gate.load_patterns(DATA / "patterns.tsv") if PRESENT else {}


def rows(rule: str, expect: str, origins: tuple[str, ...]) -> list[dict[str, str]]:
    return [r for r in FIXTURES if r["rule"] == rule and r["expect"] == expect and r.get("origin", "").startswith(origins)]


def fires(rule: str, row: dict[str, str]) -> bool:
    item = arabic_gate.Item(row["kind"], row["path"], 0, row["source"], row["value"], row["context"])
    return rule in arabic_gate.p_rules(item, CFG)


class NewClassContract:
    rule = ""
    hit_origins: tuple[str, ...] = ("owner:", "owner-speech:")
    clean_origins: tuple[str, ...] = ("owner:", "register:", "corpus:")

    def test_the_owner_example_fires(self):
        positive = rows(self.rule, "hit", self.hit_origins)
        self.assertTrue(positive, f"{self.rule}: no positive fixture of origin {self.hit_origins}")
        self.assertEqual([r["value"] for r in positive if not fires(self.rule, r)], [])

    def test_the_native_saudi_system_value_stays_clean(self):
        negative = rows(self.rule, "clean", self.clean_origins)
        self.assertTrue(negative, f"{self.rule}: no clean fixture of origin {self.clean_origins}")
        self.assertEqual([r["value"] for r in negative if fires(self.rule, r)], [])


@unittest.skipUnless(PRESENT, "gate data directory absent")
class SvoRoleOpenFlagsActorBeforeVerb(NewClassContract, unittest.TestCase):
    rule = "svo_role_open"


@unittest.skipUnless(PRESENT, "gate data directory absent")
class SpokenLexemeFlagsGulfSpeechWords(NewClassContract, unittest.TestCase):
    rule = "spoken_lexeme"


@unittest.skipUnless(PRESENT, "gate data directory absent")
class SpokenParticipleFlagsTheOwnerStatusWord(NewClassContract, unittest.TestCase):
    rule = "spoken_participle"


@unittest.skipUnless(PRESENT, "gate data directory absent")
class LetsCalqueFlagsTheLetUsVoiceWithNoOwnerValueRecorded(NewClassContract, unittest.TestCase):
    rule = "lets_calque"
    hit_origins = ("synthetic:o3",)


@unittest.skipUnless(PRESENT, "gate data directory absent")
class SecondPersonReachesTheSignInPage(NewClassContract, unittest.TestCase):
    rule = "second_person"
    hit_origins = ("owner:", "register:")


if __name__ == "__main__":
    unittest.main()
