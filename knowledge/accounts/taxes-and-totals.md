---
name: taxes-and-totals
description: Every validate of a transaction with a currency field reruns calculate_taxes_and_totals on the server, so a total typed or computed in the browser is replaced on save, and the browser computes it again in a separate JavaScript class that must agree.
triggers: ["calculate_taxes_and_totals", "taxes and totals", "grand total changes after save", "total differs between form and saved document", "erpnext.taxes_and_totals", "TaxesAndTotals", "rounded total", "rounding adjustment", "round_row_wise_tax", "discount amount recalculated", "item amount recalculated on save", "client script sets total but save overwrites it"]
product: erpnext
---

# Taxes and totals

## paths

erpnext/controllers/taxes_and_totals.py — calculate_taxes_and_totals, calculate, calculate_discounted_totals, _calculate, calculate_item_values, set_rounded_total
erpnext/controllers/accounts_controller.py — AccountsController, validate, calculate_taxes_and_totals
erpnext/public/js/controllers/taxes_and_totals.js — TaxesAndTotals, calculate_taxes_and_totals, _calculate_taxes_and_totals

## rules

MUST expect `AccountsController.validate` to call `calculate_taxes_and_totals` on every save of a doctype that has a `currency` field, after it sets the taxes from the template.
MUST expect the Python class to run the whole calculation in its constructor, so building it is the recalculation.
MUST expect item rates, discounts, amounts, taxes, totals, rounding adjustment and, on Sales and Purchase Invoice, the advance total to be overwritten from the items and tax rows on each run.
MUST set an input the calculation reads — an item rate, a quantity, a tax row, a discount — and NEVER a computed total, because the computed field is replaced on save.
MUST expect each item amount to be rounded to that item field's precision as it is assigned.
MUST expect the browser to compute the same values in the `TaxesAndTotals` class, so a change to the Python calculation that the JavaScript class does not mirror shows as a total that changes when the user saves.
MUST expect the Accounts Settings `round_row_wise_tax` flag and the company's round-off applicable accounts to change how tax rows round.

## values

server entry: `AccountsController.calculate_taxes_and_totals`, from `validate` when the doctype has `currency`
server class: `calculate_taxes_and_totals(doc)`, calculates in `__init__`
browser class: `erpnext.taxes_and_totals`, `TaxesAndTotals`
flags read: `round_row_wise_tax`, round-off applicable accounts
advance total: Sales Invoice and Purchase Invoice only

## how

Totals on an ERPNext transaction are outputs, recomputed on every save from the rows that feed them. Two implementations produce them — one in the browser for the live form, one on the server for the stored document — and the server's wins. A total that jumps on save means the two disagree, either because a script wrote the output directly or because one implementation changed and the other did not.
