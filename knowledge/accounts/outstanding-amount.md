---
name: outstanding-amount
description: outstanding_amount on Sales Invoice, Purchase Invoice and Fees is rewritten from the Payment Ledger by set_value every time a ledger row against them is saved, never computed by the invoice's own save.
triggers: ["outstanding_amount", "update_voucher_outstanding", "outstanding amount wrong", "invoice outstanding not updated", "OUTSTANDING_DOCTYPES", "update_outstanding flag", "payment schedule outstanding", "invoice status unpaid after payment", "outstanding amount negative", "set_total_advance_paid"]
product: erpnext
---

# Outstanding amount

## paths

erpnext/accounts/utils.py — OUTSTANDING_DOCTYPES, update_voucher_outstanding, sync_payment_schedule_outstanding, get_advance_payment_doctypes
erpnext/accounts/doctype/payment_ledger_entry/payment_ledger_entry.py — on_update

## rules

MUST expect a Payment Ledger row's `on_update` to call `update_voucher_outstanding` only when its against voucher type is Sales Invoice, Purchase Invoice or Fees and its `update_outstanding` flag is `Yes`.
MUST expect `update_voucher_outstanding` to recompute the outstanding from live Payment Ledger rows filtered by party type, party and account, and to write it with `frappe.db.set_value`, so no hook on the invoice's save runs.
MUST expect the value to be rounded to the invoice's `outstanding_amount` precision and taken in account currency.
MUST expect the same call to refresh linked Dunning records, to set the invoice status with `update=True` and to notify the open form.
MUST expect a voucher of an advance payment doctype to update its total advance paid instead, and no outstanding.
MUST expect an empty query result, as on some cancels, to leave the stored value untouched.
MUST repair a wrong outstanding through its Payment Ledger rows, because a direct write to `outstanding_amount` is replaced by the next ledger row saved against the invoice.

## values

doctypes: Sales Invoice, Purchase Invoice, Fees
trigger: Payment Ledger Entry `on_update` with `update_outstanding` `Yes`
source: live Payment Ledger rows, party type, party and account
write: `frappe.db.set_value`, then `set_status(update=True)`
precision: invoice `outstanding_amount`
currency: account currency

## how

The invoice does not own its outstanding; the Payment Ledger does, and the invoice holds a cached copy written from outside. That is why editing the field, or saving the invoice, never sticks: the next payment, reconciliation or cancel against it recomputes the figure from the ledger and overwrites it.
