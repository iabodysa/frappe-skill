---
name: doctype-boilerplate
description: Saving a DocType generates its controller boilerplate only when not custom, not in_import, and developer_mode (or allow_doctype_export) is set, and make_boilerplate silently skips any file that already exists.
product: frappe
---

# Doctype boilerplate

## paths

frappe/core/doctype/doctype/doctype.py — DocType.on_update, export_doc, make_controller_template
frappe/modules/utils.py — make_boilerplate, get_doc_path
frappe/core/doctype/doctype/boilerplate/test_controller._py — IntegrationTestCase, EXTRA_TEST_RECORD_DEPENDENCIES, IGNORE_TEST_RECORD_DEPENDENCIES

## rules

MUST expect DocType.on_update to generate boilerplate only when the DocType is not custom, the write is not an import, and developer_mode or frappe.flags.allow_doctype_export is set; export_doc runs first, make_controller_template second.
MUST expect make_controller_template to write controller._py unconditionally; test_controller._py and controller.js only when the DocType is not a child table (istable false); controller_tree.js only when is_tree; and the three templates/*.html files only when has_web_view.
MUST expect make_boilerplate to SKIP writing, printing "<path> already exists, skipping..." and returning, whenever the target file already exists — it never overwrites a hand-edited controller or test file.
MUST expect the generated test file to subclass IntegrationTestCase from frappe.tests, named IntegrationTest<classname>, with an empty body and two overridable module lists, EXTRA_TEST_RECORD_DEPENDENCIES and IGNORE_TEST_RECORD_DEPENDENCIES, that control which linked DocTypes' test records load automatically.

## how

Boilerplate generation is a one-time scaffold, not a sync: it runs on every save that meets the gate, but make_boilerplate's exists-check means only a brand-new file is ever produced. A controller hand-edited after the first save is never touched again by this path, and a DocType saved outside developer_mode with allow_doctype_export unset generates nothing at all.
