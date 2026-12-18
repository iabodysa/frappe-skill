---
name: pdf-generator
description: A Print Format Builder format prints through chrome unless it stores PlutoPrint, Typst or WeasyPrint, a PlutoPrint format the renderer cannot handle falls back to chrome at print time, and on save a new one is switched to chrome while an existing one throws.
triggers: ["pdf_generator", "pdf renderer", "PlutoPrint", "chrome pdf", "Typst print format", "WeasyPrint deprecated", "wkhtmltopdf", "resolve_pdf_generator", "This format cannot use the PlutoPrint renderer", "PDF Generator set to Chromium", "WeasyPrint cannot render this format", "which engine prints my print format", "page_number print format", "print format builder beta renderer", "print format font size default"]
product: frappe
---

# PDF generator

## paths

frappe/utils/print_utils.py — resolve_pdf_generator, renders_through_generator
frappe/printing/doctype/print_format/print_format.py — STORED_RENDERERS, before_save, validate, validate_plutoprint_renderer, validate_typst_renderer, validate_weasyprint_choice, validate_weasyprint_layout, onload
frappe/printing/doctype/print_format/print_format.json — pdf_generator, page_number, font_size, draft_data, print_format_builder_beta
frappe/printing/doctype/print_format/classic_converter.py — uses_beta_renderer
frappe/utils/pdf_generator/pluto.py — plutoprint_blockers

## rules

MUST expect `resolve_pdf_generator` to keep a stored Typst or WeasyPrint choice on a builder format, to keep PlutoPrint only while `plutoprint_blockers` finds nothing, and to return chrome for every other builder format.
MUST expect a format that is not a builder format to take the explicit argument, then its own `pdf_generator`, then Print Settings `pdf_generator`, then wkhtmltopdf, with PlutoPrint still falling back to chrome when blocked.
MUST expect `before_save` to set `pdf_generator` to chrome on a builder format that is not custom and does not store PlutoPrint, Typst or WeasyPrint.
MUST expect a new format set to PlutoPrint that the renderer cannot handle to be switched to chrome on save with an alert naming the blockers, and an existing one to throw `This format cannot use the PlutoPrint renderer`.
MUST expect a new format to be refused WeasyPrint outside migrate and install, and an existing WeasyPrint format whose layout gained something WeasyPrint cannot render to throw unless its layout is unchanged from the saved one.
MUST expect a format set to Typst to be refused on save while the layout holds anything Typst cannot render.
MUST read the renderer a format will actually use from the `pdf_generator` value the form receives on load, which is the resolved one, and NEVER from the stored field alone.

## values

choices: empty, wkhtmltopdf, chrome, PlutoPrint, Typst, WeasyPrint
builder format: `print_format_builder_beta` set and none of `custom_format`, `raw_printing`, `print_designer`
stored renderers kept on a builder format: PlutoPrint, Typst, WeasyPrint
builder format fallback: chrome
other format order: argument, format `pdf_generator`, Print Settings `pdf_generator`, wkhtmltopdf
PlutoPrint blocked at print: chrome
page_number: Hide, Top Left, Top Center, Top Right, Bottom Left, Bottom Center, Bottom Right; default Hide
font_size: default 14, hidden on the form
draft_data: hidden Code field

## how

The stored renderer is a request, not a promise. Two layers rewrite it: the save path moves a format that cannot use its renderer onto chrome or refuses it, and the print path resolves again at every render and falls back to chrome for a blocked PlutoPrint format. A PDF that looks different from what the field says is usually the fallback, and the form's load value names it.
