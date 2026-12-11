---
name: source-key-whitespace
description: Server `_()` strips the source before it looks the key up and client `frappe._` looks up the raw text, so a translation row whose source carries leading or trailing whitespace serves the Desk and never serves Python, and stripping the row in place reverses the fault.
triggers: ["trailing space in translation key", "translation key trailing space", "source string ends with a space", "label has a trailing space", "untrimmed source key", "strip msg before lookup", "python strips the key and javascript does not", "the label is arabic on the form and english in the print", "the label is translated on the desk and english in the error message", "translated in the list but not in the pdf", "i trimmed the csv key and the desk label changed wording", "trimmed twin row", "csv key never matches"]
product: frappe
---

# Whitespace in a translation source key

## paths

frappe/utils/translations.py — _
frappe/public/js/frappe/translate.js — frappe._
frappe/translate.py — get_translation_dict_from_file

## rules

MUST expect server `_()` to strip the source before it builds either key, and client `frappe._` to build both keys from the text exactly as passed.
MUST expect the CSV reader to keep the source cell as written and strip the translated cell only, so a row whose source ends in a space builds a key that server `_()` never asks for.
MUST add a second row keyed on the stripped source, and MUST keep the raw row, wherever a source carries leading or trailing whitespace; the stripped row serves Python and Jinja, the raw row serves the Desk.
NEVER strip a source cell in place; the Desk still asks for the raw text, misses the row, and shows the wording another app ships for the raw key, or English.
MUST apply the same twin rows to a label that frappe, erpnext or hrms ships with trailing whitespace in its DocType JSON; the label is the key and it is not the app's to edit.
MUST compare a label in a print, an email or a server message against the same label on the form before reading a translation as present, because the two are separate lookups with separate keys.

## values

server key: the source stripped, tried as `source:context` then `source`
client key: the raw text, tried as `text:context` then `text`
CSV source cell: kept as written
CSV translated cell: stripped
row that serves both sides: none, where the source carries outer whitespace — one row per form

## how

The two lookups disagree about what the key is. The server normalises the caller's string and then
reads the dict; the client reads the dict with the string as it stands. The CSV reader sits between
them and normalises only the value, so the file can hold a key that exactly one side will ever ask
for.

Ask of a label that translates in one place and not the other: does the source carry whitespace at
either end, and which side rendered the untranslated copy? English from Python or Jinja beside
Arabic on the Desk means the row holds the raw key only. The reverse means the row was trimmed.

The fix is additive in both directions. A trimmed copy of the row gives the server its key, and the
raw row keeps giving the Desk its own, so neither side moves to a different source's wording.
