---
name: field-value-whitespace
description: Save has no general whitespace trim; only a Select field's value is stripped before it is matched against its options.
triggers: ["field value whitespace", "trailing space not trimmed", "select field strip"]
product: frappe
---

# Field value whitespace

## paths

frappe/model/base_document.py — _validate_selects

## rules

NEVER rely on save to trim whitespace from Data, Text or Long Text values; the framework has no general strip.
MUST expect only Select field values to be stripped, and only right before the options match, inside _validate_selects.
MUST trim in a client script or before_save when trailing spaces on a non-Select field must not be stored.
