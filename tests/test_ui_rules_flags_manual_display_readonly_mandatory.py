# Copyright (c) 2026, iabodysa

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUITE / "tools"))
frappe_pipes = importlib.import_module("frappe_pipes")
ui_rules = importlib.import_module("ui_rules")

HAND_RULES = """frappe.ui.form.on("Demo", {
  refresh(frm) {
    frm.toggle_display("note", frm.doc.status === "Open");
    frm.toggle_enable("customer", frm.doc.docstatus === 0);
    frm.toggle_reqd("reason", frm.doc.status === "Lost");
    const d = new frappe.ui.Dialog({fields: []});
    d.set_df_property("bank", "hidden", 1);
    d.set_df_property("iban", "read_only", 1);
    d.set_df_property("swift", "reqd", 1);
  }
});
"""
METADATA_ONLY_JSON = {
    "doctype": "DocType", "name": "Demo",
    "fields": [
        {"fieldname": "note", "fieldtype": "Data", "depends_on": "eval:doc.status==='Open'"},
        {"fieldname": "customer", "fieldtype": "Data", "read_only_depends_on": "eval:doc.docstatus>0"},
        {"fieldname": "reason", "fieldtype": "Data", "mandatory_depends_on": "eval:doc.status==='Lost'"},
    ],
}
METADATA_ONLY_JS = """frappe.ui.form.on("Demo", {
  refresh(frm) {
    frm.set_df_property("note", "description", "x");
    frm.dashboard.hide();
    block.hidden = true;
  }
});
"""
ONE_HIT = 'frappe.ui.form.on("Demo", { refresh(frm) { frm.toggle_display("note", frm.doc.flag); } });\n'


def make_app(root: Path, js: str, extra: dict[str, str] | None = None) -> str:
    pkg = root / "demo_app"
    (pkg / "demo_module" / "doctype" / "demo").mkdir(parents=True)
    (pkg / "hooks.py").write_text('app_name = "demo_app"\n')
    (pkg / "demo_module" / "doctype" / "demo" / "demo.js").write_text(js)
    for rel, text in (extra or {}).items():
        (pkg / rel).parent.mkdir(parents=True, exist_ok=True)
        (pkg / rel).write_text(text)
    return "demo_app/demo_module/doctype/demo/demo.js"


def run_gate(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = frappe_pipes.main(["ui-rules", *argv])
    return code, out.getvalue()


def hits(text: str) -> list[dict[str, str]]:
    rows = []
    for line in text.splitlines():
        if line.startswith("hit:"):
            parts = line.split(" | ")
            row = dict(p.split(":", 1) for p in parts[1:])
            row["at"] = parts[0][4:]
            rows.append(row)
    return rows


class EachHandRuleIsFlagged(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.wl = self.root / "whitelist.tsv"
        self.wl.write_text("file\trule\tfieldname\treason\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_every_rule_blocks_with_its_metadata_key(self) -> None:
        make_app(self.root, HAND_RULES)
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 1, out)
        found = {(h["rule"], h["field"]): h for h in hits(out)}
        for rule, fname in [("display", "note"), ("read_only", "customer"), ("mandatory", "reason"),
                            ("dialog_display", "bank"), ("dialog_read_only", "iban"), ("dialog_mandatory", "swift")]:
            self.assertIn((rule, fname), found, out)
        self.assertEqual(found[("display", "note")]["suggest"], 'depends_on=eval:doc.status === "Open"')
        self.assertEqual(found[("display", "note")]["doctype"], "Demo")
        self.assertEqual(found[("read_only", "customer")]["suggest"], "read_only_depends_on=eval:!(doc.docstatus === 0)")
        self.assertEqual(found[("mandatory", "reason")]["suggest"], 'mandatory_depends_on=eval:doc.status === "Lost"')
        self.assertIn("control:13/13", out)
        self.assertIn("consumed:2", out)

    def test_enclosing_if_becomes_the_condition(self) -> None:
        make_app(self.root, 'frappe.ui.form.on("Demo", { refresh(frm) {\n if (frm.doc.docstatus === 1) {\n'
                            '  frm.set_df_property("amount", "read_only", 1);\n }\n} });\n')
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 1, out)
        (hit,) = hits(out)
        self.assertEqual(hit["if"], "frm.doc.docstatus === 1")
        self.assertEqual(hit["suggest"], "read_only_depends_on=eval:doc.docstatus === 1")
        self.assertEqual(hit["evalable"], "yes")

    def test_df_mutation_and_field_wrapper_toggles_are_flagged(self) -> None:
        make_app(self.root, 'frappe.ui.form.on("Demo", { refresh(frm) {\n'
                            '  frappe.meta.get_docfield("Demo Item", "qty", frm.doc.name).reqd = 1;\n'
                            '  frm.fields_dict.terms.$wrapper.hide();\n'
                            '  frm.fields_dict.items.grid.update_docfield_property("rate", "hidden", 1);\n} });\n',
                 {"demo_module/runtime.py": 'def f(meta):\n    df = meta.get_field("total")\n    df.read_only = 1\n'})
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 1, out)
        got = {(h["rule"], h["via"], h["field"]) for h in hits(out)}
        self.assertEqual(got, {("mandatory", "df_assign", "qty"), ("display", "wrapper_hide", "terms"),
                               ("display", "update_docfield_property", "rate"),
                               ("read_only", "py_df_mutation", "total")})

    def test_site_client_scripts_are_judged_by_the_same_rules(self) -> None:
        make_app(self.root, METADATA_ONLY_JS)
        rows = self.root / "scripts.jsonl"
        rows.write_text(json.dumps({"name": "Demo Hide", "dt": "Demo",
                                    "script": "frm => frm.toggle_reqd('reason', 1);"}) + "\n")
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl), "--site-scripts", str(rows))
        self.assertEqual(code, 1, out)
        (hit,) = hits(out)
        self.assertEqual((hit["at"], hit["rule"], hit["doctype"]), ("client_script:Demo Hide:1", "mandatory", "Demo"))

    def test_base_limits_the_scope_to_added_lines(self) -> None:
        make_app(self.root, ONE_HIT)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t")
        for cmd in (["init", "-q"], ["add", "."], ["commit", "-qm", "base"]):
            subprocess.run(["git", "-C", str(self.root), *cmd], check=True, env=env, capture_output=True)
        js = self.root / "demo_app/demo_module/doctype/demo/demo.js"
        js.write_text(ONE_HIT + 'frappe.ui.form.on("Demo", { onload(frm) { frm.toggle_reqd("reason", 1); } });\n')
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl), "--base", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertEqual([(h["at"].rsplit(":", 1)[1], h["rule"]) for h in hits(out)], [("2", "mandatory")])


class MetadataAndGeneratedCodePass(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.wl = self.root / "whitelist.tsv"
        self.wl.write_text("file\trule\tfieldname\treason\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_depends_on_json_and_dom_hidden_raise_nothing(self) -> None:
        make_app(self.root, METADATA_ONLY_JS, {"demo_module/doctype/demo/demo.json": json.dumps(METADATA_ONLY_JSON)})
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 0, out)
        self.assertIn("hits:0", out)
        self.assertIn("verdict:PASS", out)

    def test_generated_bundles_are_skipped_and_source_bundles_read(self) -> None:
        make_app(self.root, METADATA_ONLY_JS, {"public/dist/js/x.bundle.ABCDEFGH.js": ONE_HIT,
                                                "public/js/y.bundle.ABCDEFGH.js": ONE_HIT,
                                                "public/js/z.bundle.js": ONE_HIT})
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 1, out)
        self.assertEqual([h["at"] for h in hits(out)], ["demo_app/public/js/z.bundle.js:1"])

    def test_zero_files_consumed_is_a_broken_gate(self) -> None:
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 2, out)
        self.assertIn("zero files consumed", out)

    def test_a_missed_control_is_a_broken_gate(self) -> None:
        make_app(self.root, METADATA_ONLY_JS)
        with mock.patch.object(ui_rules, "CONTROL_JS", ui_rules.CONTROL_JS.replace("toggle_reqd", "toggle_nothing")):
            code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 2, out)
        self.assertIn("mandatory/toggle_reqd/reason", out)


class WhitelistNeedsAReason(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.file = make_app(self.root, ONE_HIT)
        self.wl = self.root / "whitelist.tsv"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_a_row_with_a_reason_allows_the_hit(self) -> None:
        self.wl.write_text(f"file\trule\tfieldname\treason\n{self.file}\tdisplay\tnote\tflag set by a server call\n")
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 0, out)
        self.assertIn("allowed:1", out)
        self.assertIn("reason:flag set by a server call", out)

    def test_a_row_without_a_reason_is_refused_and_the_hit_stays(self) -> None:
        self.wl.write_text(f"file\trule\tfieldname\treason\n{self.file}\tdisplay\tnote\t\n")
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 2, out)
        self.assertIn("whitelist_refused:2|reason:no reason", out)
        self.assertEqual(len(hits(out)), 1)

    def test_a_wildcard_row_is_refused(self) -> None:
        self.wl.write_text(f"file\trule\tfieldname\treason\n{self.file}\tdisplay\t*\tall of them\n")
        code, out = run_gate("--root", str(self.root), "--whitelist", str(self.wl))
        self.assertEqual(code, 2, out)
        self.assertIn("wildcard", out)


if __name__ == "__main__":
    unittest.main()
