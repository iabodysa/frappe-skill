---
name: field-read-only-save
description: A DocField's read_only flag never filters what save sends or stores, because save.js, savedocs and base_document carry no field-level read_only check, so a before_save toggle that clears read_only is dead code and a constant client read_only toggle belongs in the DocType JSON.
product: frappe
---

# Field read_only and save

## paths

frappe/public/js/frappe/form/save.js — save
frappe/desk/form/save.py — savedocs
frappe/model/base_document.py
frappe/model/document.py — save

## rules

MUST declare a field that is read-only in every form state as `read_only: 1` in the DocType JSON and delete the client toggle that sets it on refresh.
MUST read a `before_save` handler that sets `read_only` to 0 as dead code; the save path stores the value the client sends whatever the flag.
NEVER read a `read_only` match in `document.py` as field-level; those lines read the DocType's own `read_only` and `frappe.flags.read_only`.

## how

Field-level `read_only` changes what the form lets a user type and nothing else on the way to the database: `save.js` holds no `read_only`, `savedocs` none, `base_document.py` none.
