---
name: payment-ledger
description: The Payment Ledger holds one signed amount per receivable or payable GL row, keyed to the voucher it settles, and an invoice's outstanding is the sum of the live rows whose against voucher is that invoice.
triggers: ["payment ledger entry", "Payment Ledger Entry", "against_voucher_no", "delinked", "account_type amount", "outstanding from payment ledger", "get_payment_ledger_entries", "QueryPaymentLedger", "get_voucher_outstandings", "why does payment ledger have no debit credit", "advance payment ledger entry", "receivable payable subledger", "payment reconciliation ledger"]
product: erpnext
---

# Payment Ledger

## paths

erpnext/accounts/utils.py — get_payment_ledger_entries, create_payment_ledger_entry, delink_original_entry, QueryPaymentLedger, get_voucher_outstandings, get_outstanding_invoices
erpnext/accounts/doctype/payment_ledger_entry/payment_ledger_entry.py — PaymentLedgerEntry, on_update
erpnext/accounts/general_ledger.py — make_gl_entries, make_reverse_gl_entries

## rules

MUST expect a Payment Ledger row only for a GL row whose account has account type Receivable or Payable in the voucher's company; every other GL row writes none.
MUST read `amount` as signed by the account type: debit minus credit on a Receivable account, credit minus debit on a Payable account, so an invoice row is positive and the payment that settles it is negative on both sides.
MUST expect the sign to flip once more on a cancel row.
MUST expect `against_voucher_type` and `against_voucher_no` to fall back to the row's own voucher when the GL row carries no against voucher, so an invoice is its own against voucher.
MUST compute what a voucher still owes as the sum of `amount` over rows with `delinked` 0, grouped by against voucher type, against voucher and party, which is the query `QueryPaymentLedger` builds.
MUST expect a GL row carrying an advance voucher to write a second row against that advance.
MUST expect each row to copy the GL row's accounting dimensions, cost center, project, finance book and due date.
MUST read a reconciliation as Payment Ledger rows whose against voucher points at the invoice, never as a change to the invoice's own rows.

## values

source rows: GL rows on Receivable or Payable accounts
amount Receivable: debit minus credit
amount Payable: credit minus debit
cancel row: sign flipped, `delinked` set to the cancel flag
against voucher: GL `against_voucher`, else the row's own voucher
outstanding: sum of `amount` where `delinked` 0, grouped by against voucher and party
currencies: `amount` company currency, `amount_in_account_currency` account currency

## how

The GL answers "what moved through this account"; the Payment Ledger answers "who still owes what against which document". It drops debit and credit for one signed amount so that settling is addition: the invoice row and every payment, credit note or journal row pointed at it sum to the outstanding. A wrong outstanding is therefore a row with the wrong against voucher, the wrong party, or a `delinked` flag that should not be set — find that row before touching the invoice.
