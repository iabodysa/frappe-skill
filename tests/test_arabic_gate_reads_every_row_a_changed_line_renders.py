# Copyright (c) 2026, iabodysa

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import arabic_gate

DATA = Path(arabic_gate.default_data())
NATIVE = "لا يطلع عليه إلا الموظف."
LITERAL = "يطلع عليه الموظف فقط."
ROWS = [f"Old row,{LITERAL},", f"Help,{LITERAL},", f"Help,{NATIVE},Login link"]
WORDING = ("rule\tkind\tvalue\tsource\tcontext\n-\tarticle\tال\t\t\n"
           "-\tdate_head\tتاريخ\t\t\n-\thijri\tهجري\t\t\n")


def _git(checkout: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=checkout, capture_output=True, check=True)


def lint(checkout: Path, rules: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / "frappe-pipes"), "arabic-lint", "--root", str(checkout),
                           "--base", "HEAD", "--app-rules", str(rules), *extra],
                          capture_output=True, text=True, check=False)


@unittest.skipUnless((DATA / "patterns.tsv").exists(), "gate data directory absent")
class ArabicGateReadsEveryRowAChangedLineRenders(unittest.TestCase):

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.checkout = Path(self.scratch.name) / "app"
        package = self.checkout / "demoapp"
        (package / "translations").mkdir(parents=True)
        (package / "templates").mkdir()
        (self.checkout / ".ctl.toml").write_text('[project]\napp = "demoapp"\nlanguage = "ar"\n', encoding="utf-8")
        (package / "modules.txt").write_text("Demoapp\n", encoding="utf-8")
        (package / "translations" / "ar.csv").write_text("".join(r + "\n" for r in ROWS), encoding="utf-8")
        (package / "templates" / "box.html").write_text("<div>\n</div>\n", encoding="utf-8")
        (package / "box.js").write_text("frappe.ready(() => {});\n", encoding="utf-8")
        self.rules = Path(self.scratch.name) / "none"
        _git(self.checkout, "init", "-q", ".")
        _git(self.checkout, "config", "user.email", "test@example.com")
        _git(self.checkout, "config", "user.name", "Test")
        _git(self.checkout, "add", ".")
        _git(self.checkout, "commit", "-q", "-m", "base")

    def tearDown(self):
        self.scratch.cleanup()

    def render(self, rel: str, line: str) -> None:
        path = self.checkout / "demoapp" / rel
        path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")

    def test_a_template_line_that_renders_an_unchanged_literal_row_blocks_naming_that_row(self):
        self.render("templates/box.html", '<p>{{ _("Old row") }}</p>')
        result = lint(self.checkout, self.rules)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("csv_changed=0", result.stdout)
        self.assertIn("rendered_unchanged_rows=1", result.stdout)
        self.assertIn("ar.csv:1|faqat_final|", result.stdout)
        self.assertIn("|rendered_by:demoapp/templates/box.html:3", result.stdout)

    def test_an_unrelated_template_line_passes_and_renders_nothing(self):
        self.render("templates/box.html", '<span class="probe"></span>')
        result = lint(self.checkout, self.rules)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("rendered_keys=0", result.stdout)

    def test_a_context_call_reads_its_context_row_and_a_plain_call_reads_the_plain_row(self):
        self.render("templates/box.html", '<a>{{ _("Help", context="Login link") }}</a>')
        self.render("box.js", 'frappe.msgprint(__("Help", null, "Login link"));')
        scoped = lint(self.checkout, self.rules)
        self.assertEqual(scoped.returncode, 0, scoped.stdout)
        self.assertIn("rendered_keys=1 rendered_rows=1", scoped.stdout)
        self.render("box.js", 'frappe.msgprint(__(\n\t"Help"\n));')
        plain = lint(self.checkout, self.rules)
        self.assertEqual(plain.returncode, 1, plain.stdout)
        self.assertIn("ar.csv:2|faqat_final|", plain.stdout)
        self.assertIn("|rendered_by:demoapp/box.js:3", plain.stdout)

    def test_the_owner_whitelist_in_the_app_rules_directory_loads_without_the_flag(self):
        rules = Path(self.scratch.name) / "rules"
        rules.mkdir()
        (rules / "wording_checks.tsv").write_text(WORDING, encoding="utf-8")
        owner = rules / "whitelist-owner.tsv"
        owner.write_text("rule\tmatch_kind\tmatch\treason\n*\tsource\tOld row\tprobe owner ruling\n", encoding="utf-8")
        self.render("templates/box.html", '<p>{{ _("Old row") }}</p>')
        bare = lint(self.checkout, rules)
        flagged = lint(self.checkout, rules, "--whitelist", str(owner))
        self.assertEqual(bare.returncode, 0, bare.stdout)
        self.assertEqual(bare.stdout, flagged.stdout)
        self.assertIn("whitelisted:", bare.stdout)
        self.assertNotIn("whitelisted:0", bare.stdout)


if __name__ == "__main__":
    unittest.main()
