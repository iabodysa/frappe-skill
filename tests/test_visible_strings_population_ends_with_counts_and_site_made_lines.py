# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import visible_strings


class VisibleStringsPopulationEndsWithCountsAndSiteMadeLines(unittest.TestCase):

    def test_site_made_counts_only_the_rows_whose_origin_is_the_site(self):
        result = {"site": "s", "days": 90, "cutoff": "c", "frappe_version": "1", "q1": [], "q2": [], "q3": [],
                  "q3_unknown": "", "q4": ["frappe"],
                  "q5": [("custom_field", "A", "D", "f", "site"), ("custom_field", "B", "D", "g", "app"),
                         ("property_setter", "C", "D", "h", "app")]}
        lines = visible_strings.population_lines(result)
        self.assertIn("q5|counts|q1|0|q2|0|q3|0|custom_field|2|property_setter|1", lines)
        self.assertEqual(lines[-1], "q5|site_made|custom_field|1|property_setter|0")
