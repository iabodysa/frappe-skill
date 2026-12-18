---
name: report-from-ledger
description: General Ledger and Trial Balance read GL Entry rows and Accounts Receivable and Payable read Payment Ledger rows, so a wrong figure is a wrong ledger row and the fix starts at the voucher that wrote it.
triggers: ["report from ledger", "general ledger report wrong", "trial balance wrong", "accounts receivable wrong", "accounts payable ageing wrong", "which table does general ledger report read", "show_cancelled_entries", "report shows cancelled voucher", "receivable report does not match general ledger", "find the voucher that wrote the bad row", "wrong report wrong ledger", "financial report mismatch"]
product: erpnext
---

# Report from ledger

## paths

erpnext/accounts/report/general_ledger/general_ledger.py — execute, get_gl_entries, get_conditions
erpnext/accounts/report/trial_balance/trial_balance.py — execute
erpnext/accounts/report/accounts_receivable/accounts_receivable.py — execute, ReceivablePayableReport
erpnext/accounts/doctype/gl_entry/gl_entry.py — GLEntry
erpnext/accounts/doctype/payment_ledger_entry/payment_ledger_entry.py — PaymentLedgerEntry

## rules

MUST expect the General Ledger report to select from `tabGL Entry` and to add `is_cancelled = 0` unless `show_cancelled_entries` is ticked.
MUST expect the Trial Balance to aggregate GL Entry rows.
MUST expect Accounts Receivable and Accounts Payable to read Payment Ledger rows with `delinked` 0, through `ReceivablePayableReport`.
MUST expect each of these reports to apply the reader's match conditions on the ledger doctype it reads, so two users can see different totals from the same filters.
MUST explain a figure that disagrees with a document by listing the ledger rows the report read for that account, party or voucher, then opening the voucher whose rows are wrong.
MUST expect a receivable that disagrees with the General Ledger on the same party to be a GL row with no matching Payment Ledger row, or the reverse, and to point at one voucher.
MUST fix the voucher — cancel and amend, reconcile, or repost — and NEVER the report, the stored outstanding, or the ledger rows.
MUST check the Repost Item Valuation queue before trusting a stock-account balance dated after a back-dated stock entry.

## values

General Ledger: GL Entry, `is_cancelled = 0` unless `show_cancelled_entries`
Trial Balance: GL Entry
Accounts Receivable, Accounts Payable: Payment Ledger Entry, `delinked = 0`
permission: match conditions on the ledger doctype the report reads

## how

A ledger report computes nothing the ledger does not hold. Each figure is a sum over rows that a voucher wrote, so a wrong total has a short list of possible causes: a voucher posted to the wrong account or party, a row missing from one ledger and present in the other, a cancel that left rows live, or a stock repost still waiting. Filter the report down to the account or party, read the voucher numbers on the rows, and the voucher that wrote the bad row is the thing to correct.
