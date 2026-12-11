---
name: translated-doctype-record-names
description: translated_doctype makes Link displays and link search translate a record name through the Translation table; the DocType's own list subject column and print header name do not follow it.
product: frappe
---

# Translated record names (translated_doctype)

## paths

frappe/translate.py — get_translated_doctypes (DocType flag plus Property Setter value 1)
frappe/boot.py — bootinfo.translated_doctypes
frappe/public/js/frappe/form/controls/link.js — is_translatable, get_translated
frappe/public/js/frappe/form/formatters.js — get_link_display_value
frappe/public/js/frappe/list/list_view.js — get_subject_text, get_list_row_html Link branch
frappe/public/js/frappe/form/toolbar.js — set_title
frappe/desk/search.py — search_widget (translated branch, page_translated)
frappe/desk/reportview.py — translatable flag for Link to a translated doctype
frappe/templates/print_formats/standard_macros.html — doc.get_formatted translated=df.translatable

## rules

MUST read the flag from boot: DocType.translated_doctype or a Property Setter translated_doctype=1; a change shows after a boot reload.
MUST expect Link controls, Link formatters, list-view Link columns and link search to translate the name or title_field value via the Translation table (source_text = English name, language).
MUST expect the DocType's OWN list subject column to stay untranslated; get_subject_text returns the raw value.
MUST expect the form title to translate whenever the name or title_field text has a Translation row, flag or no flag; toolbar.set_title calls __(title).
MUST expect print to translate a Link value only where the field's translatable flag is set; the standard print heading translates doc.name unconditionally.
MUST expect link search to match the Arabic text only when the flag is set; search.py then loads all rows and filters on the translated label.

## how

The flag is a boot list, not a per-user setting. A translated doctype turns search paging off, so a large table costs a full read per keystroke.
