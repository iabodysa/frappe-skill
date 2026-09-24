---
name: form-layout-breaks
description: Tab Break, Section Break and Column Break are layout-only rows the client turns into containers, so a tab is auto-inserted when the first visible field is not a Tab Break, every tab opens its own implicit section, collapsible silently does nothing without a rendered label, a collapsed section still runs every dependency and every mandatory check, and only Tab Break honours permlevel.
triggers: ["Tab Break", "Section Break", "Column Break", "tab break", "section break", "column break", "form layout", "doctype layout", "collapsible", "collapsible_depends_on", "hide_border", "hide_label", "is_first_tab", "__details", "Details tab", "empty-section", "hide-control", "form-section", "form-column", "tab-pane", "make_tab", "make_section", "make_column", "make_field", "refresh_sections", "refresh_tabs", "refresh_section_collapse", "resize_all_columns", "has_missing_mandatory", "expanded_by_user", "set_tab_as_active", "field_order", "sort_fields", "insert_after", "no_value_fields", "toggle_display", "grid_row_form", "why did a Details tab appear that i never added", "my first tab is not the first tab", "fields i put at the top ended up in a tab i did not create", "the section will not collapse even though i ticked collapsible", "collapsible does nothing", "my collapsed section keeps reopening", "the section forgets it was collapsed after reload", "a collapsible section refuses to stay closed", "hiding a section did not hide the fields inside it", "i hid the section break but the fields are still required", "a field inside a collapsed section still blocks save", "mandatory still fires on a hidden section", "how many columns can a section hold", "five columns look wrong", "my columns are uneven", "an empty box appears where a section has no fields", "an empty section is still rendered", "an empty tab still shows", "permlevel on a section break does nothing", "how do i hide a whole tab by role", "does permlevel work on a section", "why did my field order change after i added a custom field", "insert_after is being ignored", "idx does not control the order", "do tabs work inside a child table row", "tabs in a grid row form", "a column break with no section above it"]
product: frappe
---

# Form layout breaks

## paths

frappe/public/js/frappe/form/layout.js — Layout.render, Layout.add_default_tabs, Layout.make_tab, Layout.make_section, Layout.make_column, Layout.make_field, Layout.refresh_sections, Layout.refresh_tabs, Layout.refresh_section_collapse, Layout.refresh_dependency, Layout.set_tab_as_active, Layout.is_tabbed_layout
frappe/public/js/frappe/form/section.js — Section.make, Section.make_head, Section.collapse, Section.refresh, Section.has_missing_mandatory
frappe/public/js/frappe/form/column.js — Column.resize_all_columns
frappe/public/js/frappe/form/tab.js — Tab.refresh, Tab.toggle
frappe/public/js/frappe/form/form.js — Form.toggle_display
frappe/public/js/frappe/form/grid_row_form.js — GridRowForm.render
frappe/model/meta.py — Meta.sort_fields, Meta._update_fields_based_on_order
frappe/model/document.py — Document._validate_mandatory
frappe/model/__init__.py — no_value_fields

## rules

MUST put a Tab Break FIRST when a form is tabbed at all; the client looks for the first field whose `hidden` is falsy, and unless that field is itself a Tab Break it splices a synthetic tab labelled Details in at position zero, so every field above the first real Tab Break silently lands in a tab nobody declared.
NEVER read that synthetic tab as a rendering accident; it carries the fieldname `__details` and it is a real tab in `this.fields`, so it shifts every later index and it shows in the tab bar.
MUST expect a Tab Break to open its own section without one being declared; `make_tab` clears the current section and immediately makes a bare Section Break, so a Column Break written as the first thing inside a tab still sits inside a real section.
MUST expect a Column Break with no section anywhere above it to produce both a section and a column; `make_field` creates whichever of the two is missing before it places any control, so an orphan column is not reachable.
MUST give a Section Break a label and leave `hide_label` off before setting `collapsible`; the head is built only when both hold, `collapse()` returns immediately while the head is missing, and the section then stays open with `collapsible` still set and `refresh_section_collapse` still calling it on every refresh — a failure that announces nothing.
MUST set `css_class` on a collapsible Section Break for its open or closed state to survive a reload; the state is written to `localStorage` under the `css_class` and never under the fieldname, so a section without one reopens at its default every time.
NEVER expect `collapsible_depends_on` to close a section whose fields are incomplete; a section holding an empty mandatory field, or one the user opened by hand, is forced open regardless of what that expression evaluates to.
NEVER treat collapsing as hiding; `depends_on`, `mandatory_depends_on` and `read_only_depends_on` are evaluated for every field in the layout whatever its section's state, and the server's `_validate_mandatory` reads no layout at all, so a collapsed section still blocks save.
MUST hide a whole tab by role through the Tab Break's own `permlevel`; `Tab.refresh` is the only one of the three that calls `get_perm`.
NEVER set `permlevel` on a Section Break expecting it to hide anything; `Section.refresh` reads only `hidden` and `hidden_due_to_dependency`, so the permlevel on that row is inert.
NEVER expect `toggle_display` on a break to change the fields under it; it flips that one row's own `hidden`, and the fields keep their own state while the wrapper hides them visually.
MUST expect an empty section to stay on screen as a visible empty box unless its parent is a tab pane or a form page; only there does `refresh_sections` mark it `empty-section`. An empty tab is always hidden by `Tab.refresh`.
MUST order fields through `field_order`, not through `idx` and not through `insert_after`; `sort_fields` rewrites every `idx` from `field_order`, and when `field_order` covers every field it returns on the spot and no `insert_after` is read at all.
NEVER read Tab Break as unavailable inside a child table row form; `GridRowForm` renders tabs normally, and the only difference is that the first visible tab is forced active and the URL hash is not consulted.
NEVER rely on `reqd`, `fetch_from` or a stored value on any of the three; all three fieldtypes sit in `no_value_fields`, which keeps them out of the stored columns and out of mandatory validation entirely.

## values

fieldtypes: Tab Break, Section Break, Column Break — all three in `no_value_fields`
synthetic tab: label Details, fieldname `__details`, spliced at index 0
columns per section: no maximum; width is `cint(12/columns)`, except exactly five columns, which is special-cased to `col-sm-20`
collapse persistence key: `<css_class>-closed` in localStorage
forces a collapsible section open: an empty mandatory field inside it, or `expanded_by_user`
honours permlevel: Tab Break only
hides an empty container: tab always; section only inside a tab pane or a form page

## how

These three rows carry no value. The client walks the field list in order and turns each one into a
container, so the layout is a consequence of position rather than of nesting, and a break placed
wrongly is never rejected — it just produces a shape nobody intended.

Two of the traps are silent. A collapsible section without a rendered label keeps its flag and never
collapses, because the code that collapses it needs the head that only a label builds. And a section
that does collapse hides nothing from the framework: every dependency expression and every mandatory
check runs on the fields inside it, on the client and again on the server, so collapsing is a way to
shorten a form and never a way to relax it.

Order is the third trap. `field_order` on the meta is the authority, it rewrites every `idx` as it
goes, and when it already names every field it never looks at `insert_after`, so a custom field
placed by `insert_after` on a DocType whose order is fully declared lands wherever `field_order`
puts it.
