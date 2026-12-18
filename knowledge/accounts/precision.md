---
name: precision
description: doc.precision returns None for any field that is not Currency, Float or Percent, and flt with a None precision does not round, so rounding a value through the wrong field silently keeps every decimal.
triggers: ["precision", "doc.precision", "flt precision", "get_field_precision", "currency precision", "float precision", "rounding method", "Banker's Rounding", "Commercial Rounding", "round final values", "rounding difference totals", "flt does not round", "number of decimals currency field", "sum of rounded rows differs from rounded sum"]
product: frappe
---

# Precision

## paths

frappe/model/document.py — precision
frappe/model/meta.py — get_field_precision, get_precision_from_currency_format
frappe/utils/data.py — flt, rounded, get_currency_precision
erpnext/controllers/taxes_and_totals.py — calculate_taxes_and_totals, calculate_item_values
erpnext/accounts/general_ledger.py — get_debit_credit_difference

## rules

MUST expect `doc.precision(fieldname)` to return a number only for a Currency, Float or Percent field and `None` for every other field type, and to cache the answer per document and field.
MUST expect `flt(value, None)` to convert without rounding, so `flt(x, doc.precision("some_int_or_data_field"))` keeps every decimal.
MUST expect `get_field_precision` to take the field's own `precision` first, then for Currency the system Currency Precision default, then the currency's number format, and for any other type the Float Precision default or 3.
MUST expect `flt` to round with the System Settings rounding method, which falls back to `Banker's Rounding (legacy)` when unset, so `flt(42.5, 0)` gives 42.
MUST round each stored value once, at the field's precision, at the point it is assigned, and compute from unrounded intermediates, the way `calculate_taxes_and_totals` assigns each item amount.
MUST expect a total of rounded rows to differ from the rounded total of raw rows, and MUST expect ERPNext to compare ledgers on rounded rows, as `get_debit_credit_difference` does.
MUST pass `parentfield` to `precision` for a child-table field read from the parent.

## values

precision returns: int for Currency, Float, Percent; None otherwise
cache: `_precision` on the document, per parentfield and field
Currency order: field precision, `currency_precision` default, currency number format
other numeric: field precision, `float_precision` default, else 3
rounding: System Settings `rounding_method`, default `Banker's Rounding (legacy)`
flt with None: no rounding

## how

Precision is a property of the field, not of the number, so rounding is only as right as the field named in the call. The quiet failure is naming a field of the wrong type: the call returns `None`, `flt` takes that as "do not round", and the value lands with fifteen decimals that a report later sums into a visible cent.

Round where a value is stored, not along the way. Rounding intermediates compounds the error across rows; rounding only the stored field keeps each row exact to its own precision and leaves the remaining difference to the round-off row.
