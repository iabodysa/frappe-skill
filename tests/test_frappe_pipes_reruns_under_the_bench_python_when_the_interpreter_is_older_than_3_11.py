# Copyright (c) 2026, iabodysa

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import frappe_pipes


class FrappePipesRerunsUnderTheBenchPythonWhenTheInterpreterIsOlderThan311(unittest.TestCase):

    def test_a_current_interpreter_runs_in_place(self):
        self.assertIsNone(frappe_pipes.bench_python_for_old_interpreter((3, 11, 9), {}))
        self.assertIsNone(frappe_pipes.bench_python_for_old_interpreter((3, 14, 0), {}))

    def test_an_older_interpreter_is_sent_to_the_bench_env_python(self):
        with tempfile.TemporaryDirectory() as root:
            python = Path(root) / "env" / "bin" / "python"
            python.parent.mkdir(parents=True)
            python.write_text("")
            found = frappe_pipes.bench_python_for_old_interpreter((3, 10, 12), {"FRAPPE_BENCH_ROOT": root})
            self.assertEqual(found, python)

    def test_an_older_interpreter_without_a_bench_python_is_refused(self):
        with self.assertRaises(SystemExit):
            frappe_pipes.bench_python_for_old_interpreter((3, 10, 12), {})
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(SystemExit):
                frappe_pipes.bench_python_for_old_interpreter((3, 10, 12), {"FRAPPE_BENCH_ROOT": root})

    def test_the_help_states_the_rule(self):
        parser, _ = frappe_pipes.build_parser()
        self.assertIn("FRAPPE_BENCH_ROOT/env/bin/python", parser.epilog)
