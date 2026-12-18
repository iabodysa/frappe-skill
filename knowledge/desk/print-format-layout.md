---
name: print-format-layout
description: A Print Format Builder layout (format_data) is normalised before it prints — an empty one prints the DocType default, a broken condition keeps the block visible, empty table columns vanish, and Static Text and barcode values print literally with no field placeholders.
triggers: ["format_data", "print format builder layout", "layout json", "sections", "columns", "header", "footer", "page", "letter_head", "background", "visible_if", "row_condition", "column_condition", "table_columns", "field_borders", "grid_borders", "show_label", "show_empty", "field_orientation", "justify", "Static Text", "Linked Field", "link_path", "Barcode", "barcode_value", "Repeater", "repeater_columns", "table_style", "text_top_left", "normalise_layout", "prune_table_columns", "a column disappeared from my printed table", "my condition is wrong but the section still prints", "the section heading is missing on the print", "placeholder in static text prints as typed", "linked field prints blank", "letter head ignored on builder format", "a new print format prints the default layout"]
product: frappe
---

# Print format layout

## paths

frappe/utils/print_format_generator.py — PrintFormatGenerator, get_layout, normalise_layout, clean_background, get_letterhead, layout_page_settings, prune_table_columns, eval_condition, condition_locals, filter_conditional_rows, prepare_html, prepare_barcode, prepare_linked_field, process_margin_texts, JUSTIFY_MODES, BACKGROUND_IMAGE_URL
frappe/templates/print_format/print_format.html — has_content, section_style, col_gap
frappe/templates/print_format/macros.html — justify_classes, render_field
frappe/templates/print_format/macros/Data.html — show_empty, show_label, allow_page_break
frappe/templates/print_format/macros/StaticText.html — text
frappe/templates/print_format/macros/Barcode.html — bval, barcode_value
frappe/templates/print_format/macros/Table.html — table_style, table_bordered, table_header
frappe/templates/print_format/macros/Repeater.html — template

## rules

MUST expect an empty `format_data` to print the DocType's default layout until the first save, a JSON list to throw the classic-layout message, and unreadable JSON to log an Error Log and print an empty layout.
MUST expect `normalise_layout` to drop every section, column and field that is not a dict, to convert a string header or footer from HTML, and to drop a `justify` outside the four modes.
MUST expect `page.size` to apply only when it is a Print Settings `pdf_page_size` option other than Custom, and `page.orientation` only when it is Portrait or Landscape; anything else falls back to Print Settings.
MUST expect the letter head order to be the explicit argument, then the layout's `letter_head` key, where an empty value means none, then the document's field, then the default Letter Head; Print Settings `with_letterhead` off, or a name that no longer exists, prints none with no error.
MUST expect `background.image` to be dropped unless it starts with `/` or `http(s)://`, and `opacity` to default to 100 and clamp to 0 through 100.
MUST expect `visible_if`, `column_condition` and `row_condition` to run through `frappe.safe_eval` with `doc` and `print_settings` as dicts, plus `row` for a row condition.
NEVER read a printed block as proof its condition is right; a condition that raises keeps the block visible and logs one Error Log per expression.
MUST expect a table column to be dropped when its condition is false or when every row is empty in it, `idx` excepted, and the remaining widths to be rescaled to 100.
MUST expect a labelled section to print only when a visible field in it has content, and an unlabelled section to print always; non-empty Static Text, Typst markup, a Repeater with rows and a Table with rows and columns all count as content.
MUST expect a field to print when it has a value or `show_empty` is set, its label to pass through `_()`, and `allow_page_break` to default on only for Text Editor.
MUST expect Static Text to print each line through `_()`, escaped, joined by line breaks, with no `{fieldname}` substitution.
MUST expect a custom Barcode to print `barcode_field`'s value, else `barcode_value` literally, with CODE128 as the default format; a dragged Barcode field prints its stored value and becomes a QR code only when the field's options ask for one, whatever the builder chose.
MUST expect an HTML block to render as Jinja with `doc` as its only context variable, and not at all while hidden.
MUST expect a Linked Field to print nothing, silently, unless `link_path` is one hop over a Link field the user may read at its permlevel, the linked record grants read, and the target field passes permlevel.
MUST expect the margin texts `text_top_left` through `text_bottom_right` to render as Jinja with the print context only when they contain `{{`.

## values

layout keys read: header, footer, sections, page, letter_head, background, text_top_left, text_top_center, text_top_right, text_bottom_left, text_bottom_center, text_bottom_right
justify modes: space-between, space-evenly, center, right-end
section defaults: gap 20px, 0 under field_borders; cell_padding 8px; column width is a flex-grow weight
show_label: show (default), hide, inline; inline also when the section's field_orientation is left-right
table defaults: table_style lined, table_bordered true unless false, table_header styled unless plain or none
repeater token: `{"t": "f", "v": fieldname}` prints `row.get_formatted`, any other `t` prints `v` escaped; align left, center, right; color only `#rrggbb`
renderer: fieldtype with spaces removed, Markdown Editor as Markdown, template `macros/<renderer>.html`

## how

The stored JSON is a request that the generator edits before Jinja sees it. It throws away shapes it does not know, evaluates every condition, prunes table columns and resolves linked values, and each of those steps fails quietly: a bad condition shows the block, a missing permission blanks a Linked Field, an empty column disappears. When a print differs from the builder canvas, read the processed layout, not the saved one.

Text is literal on this release. Neither Static Text nor a barcode value fills in document fields from braces; pick a DocType field, a Linked Field or an HTML block when a value must come from the record.
