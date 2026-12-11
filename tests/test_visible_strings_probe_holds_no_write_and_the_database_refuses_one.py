# Copyright (c) 2026, iabodysa

from __future__ import annotations

import ast
import os
import re
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import site_desk
import visible_strings
import visible_strings_probe

SOURCE = (TOOLS / "visible_strings_probe.py").read_text(encoding="utf-8")
WRITE_CALLS = {"save", "insert", "delete", "submit", "cancel", "set_value", "db_set", "commit",
               "delete_doc", "rename_doc", "new_doc", "bulk_insert", "deferred_insert", "set_single_value"}
WRITE_SQL = re.compile(r"^\s*(insert|update|delete|replace|alter|drop|create|truncate|rename)\b", re.I)
LIVE_SITE = os.environ.get("VISIBLE_STRINGS_SITE")


class VisibleStringsProbeHoldsNoWriteAndTheDatabaseRefusesOne(unittest.TestCase):

    def test_the_probe_calls_no_framework_write(self):
        tree = ast.parse(SOURCE)
        called = {node.func.attr for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                  and ast.unparse(node.func.value) != "sys.path"}
        self.assertEqual(called & WRITE_CALLS, set())

    def test_the_only_write_statement_is_the_zero_row_refusal_control(self):
        tree = ast.parse(SOURCE)
        writes = [node.value for node in ast.walk(tree)
                  if isinstance(node, ast.Constant) and isinstance(node.value, str) and WRITE_SQL.match(node.value)]
        self.assertEqual(writes, [visible_strings_probe.WRITE_CONTROL_SQL])
        self.assertIn("where 1 = 0", visible_strings_probe.WRITE_CONTROL_SQL)

    def test_the_probe_reads_inside_a_read_only_transaction_and_rolls_back(self):
        main = next(node for node in ast.parse(SOURCE).body
                    if isinstance(node, ast.FunctionDef) and node.name == "main")
        text = ast.unparse(main)
        self.assertIn("with frappe.db.read_only():", text)
        self.assertIn("frappe.db.rollback()", text.split("finally:", 1)[1])

    @unittest.skipUnless(LIVE_SITE and os.environ.get("FRAPPE_BENCH_ROOT"),
                         "set FRAPPE_BENCH_ROOT and VISIBLE_STRINGS_SITE to run against a local site")
    def test_the_database_refuses_a_write_inside_the_probe_transaction(self):
        bench = site_desk.bench_for(LIVE_SITE)
        result, error = site_desk.probe(bench, {"site": LIVE_SITE, "control_only": True, "write_control": True},
                                        timeout=300, script=visible_strings.PROBE)
        self.assertIsNotNone(result, error)
        self.assertTrue(result["write_control"].startswith("refused:"), result)
        self.assertEqual(result["db_writes"], 0)
        self.assertTrue(result["read_only"])


if __name__ == "__main__":
    unittest.main()
