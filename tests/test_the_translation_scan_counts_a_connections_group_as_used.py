# Copyright (c) 2026, iabodysa

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))

import check_translations
from ctlkit import translate

DOCTYPE = {
    "doctype": "DocType",
    "name": "Demo Building",
    "fields": [{"fieldname": "title", "fieldtype": "Data", "label": "Title"}],
    "links": [{"group": "Rooms and Beds", "link_doctype": "Demo Room",
               "link_fieldname": "building"}],
}

CUSTOM = {
    "doctype": "Address",
    "sync_on_migrate": 1,
    "custom_fields": [{"dt": "Address", "fieldname": "demo_building", "fieldtype": "Link",
                       "label": "Demo Building Link", "options": "Demo Building"}],
    "property_setters": [],
    "links": [{"group": "Housing Units", "link_doctype": "Demo Building",
               "link_fieldname": "demo_building"}],
}


class ConnectionsGroupIsUsed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "demoapp"
        self.path = self.root / "demo" / "doctype" / "demo_building" / "demo_building.json"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps(DOCTYPE), encoding="utf-8")

    def test_check_translations_counts_the_group_label(self):
        used, _warnings, _calls, _doctypes, consumed = check_translations.extract([self.root])
        self.assertEqual(consumed[0]["files"], 1)
        self.assertIn("Title", used)
        self.assertIn("Rooms and Beds", used)

    def test_translates_counts_the_group_label(self):
        texts = {s.text for s in translate.extract_json_strings(self.path, self.root)}
        self.assertIn("Title", texts)
        self.assertIn("Rooms and Beds", texts)


class CustomJsonConnectionsGroupIsUsed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "demoapp"
        self.path = self.root / "demo" / "custom" / "address.json"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps(CUSTOM), encoding="utf-8")

    def test_check_translations_counts_the_custom_group_label(self):
        used, _warnings, _calls, _doctypes, consumed = check_translations.extract([self.root])
        self.assertEqual(consumed[0]["files"], 1)
        self.assertIn("Demo Building Link", used)
        self.assertIn("Housing Units", used)

    def test_translates_counts_the_custom_group_label(self):
        texts = {s.text for s in translate.extract_json_strings(self.path, self.root)}
        self.assertIn("Demo Building Link", texts)
        self.assertIn("Housing Units", texts)


if __name__ == "__main__":
    unittest.main()
