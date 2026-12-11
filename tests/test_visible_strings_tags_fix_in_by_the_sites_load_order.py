# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import visible_strings
import visible_strings_probe as probe

PROD_ORDER = ["frappe", "erpnext", "hrms", "lending", "zatca_erpgulf", "offsite_backups",
              "ksa_compliance", "afmco", "insights"]
LOCAL_ORDER = ["frappe", "erpnext", "afmco", "hrms", "payments", "lending"]


class VisibleStringsTagsFixInByTheSitesLoadOrder(unittest.TestCase):

    def test_an_app_loaded_before_afmco_that_supplies_the_string_is_fixed_in_the_afmco_csv(self):
        self.assertEqual(probe.fix_in("hrms", "hrms", PROD_ORDER, "afmco"), "afmco_csv")
        self.assertEqual(probe.fix_in("erpnext", "none", PROD_ORDER, "afmco"), "afmco_csv")
        self.assertEqual(probe.fix_in("afmco", "afmco", PROD_ORDER, "afmco"), "afmco_csv")

    def test_an_app_loaded_after_afmco_or_site_data_is_fixed_as_a_site_translation(self):
        self.assertEqual(probe.fix_in("erpnext", "insights", PROD_ORDER, "afmco"), "site_translation")
        self.assertEqual(probe.fix_in("insights", "none", PROD_ORDER, "afmco"), "site_translation")
        self.assertEqual(probe.fix_in("site", "erpnext", PROD_ORDER, "afmco"), "site_translation")
        self.assertEqual(probe.fix_in("erpnext", "db_translation", PROD_ORDER, "afmco"), "site_translation")
        self.assertEqual(probe.fix_in("UNMAPPED", "none", PROD_ORDER, "afmco"), "site_translation")

    def test_the_order_comes_from_the_site_so_one_string_tags_differently_per_site(self):
        self.assertEqual(probe.fix_in("hrms", "hrms", PROD_ORDER, "afmco"), "afmco_csv")
        self.assertEqual(probe.fix_in("hrms", "hrms", LOCAL_ORDER, "afmco"), "site_translation")

    def test_an_anchor_app_missing_from_the_site_is_refused(self):
        with self.assertRaises(ValueError):
            probe.fix_in("hrms", "hrms", ["frappe", "hrms"], "afmco")

    def test_a_label_named_after_an_email_is_skipped_and_never_kept(self):
        strings = probe.Strings()
        strings.add("someone@example.com", "", "site", "workspace_title", "Workspace:someone@example.com")
        (row,) = strings.rows.values()
        self.assertEqual(row["skip"], "personal_name")
        self.assertNotIn("@", row["source"] + "".join(row["where"]))

    def test_a_translate_call_in_a_portal_template_enters_the_population(self):
        with tempfile.TemporaryDirectory() as scratch:
            page = Path(scratch) / "includes" / "banner_extension.html"
            page.parent.mkdir()
            page.write_text('<p>{{ _("Leave, attendance and salary slips") }}</p>\n', encoding="utf-8")
            self.assertIn("Leave, attendance and salary slips", probe.code_strings(Path(scratch)))

    def test_population_prints_q3_unknown_with_its_reason_never_zero(self):
        result = {"site": "s", "days": 90, "cutoff": "c", "frappe_version": "16", "q4": ["frappe", "afmco"],
                  "q1": [["Employee", "erpnext", 3, 1, 2]], "q2": [], "q3": [],
                  "q3_unknown": "no_report_or_page_route_in_window:route_history_table_absent",
                  "q5": [["custom_field", "Iqama", "Employee", "iqama", "site"]]}
        lines = visible_strings.population_lines(result)
        self.assertTrue(lines[0].startswith("fmt:population"))
        self.assertIn("q3|unknown|no_report_or_page_route_in_window:route_history_table_absent", lines)
        self.assertIn("q5|counts|q1|1|q2|0|q3|unknown|custom_field|1|property_setter|0", lines)
        self.assertIn("q5|site_made|custom_field|1|property_setter|0", lines)


if __name__ == "__main__":
    unittest.main()
