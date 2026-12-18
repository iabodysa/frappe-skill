---
name: ledger-cancel
description: Cancelling a voucher flags its GL rows cancelled and posts mirror rows that are flagged cancelled too, while the Immutable Ledger setting leaves every row live and posts the mirror rows on today's date instead.
triggers: ["make_reverse_gl_entries", "cancel gl entries", "is_cancelled gl entry", "On cancellation of", "immutable ledger", "enable_immutable_ledger", "cancelled invoice still in general ledger", "reverse gl entry posting date", "why do cancelled entries show twice", "delinked payment ledger entry", "amend voucher ledger", "never update gl entry directly"]
product: erpnext
---

# Ledger on cancel

## paths

erpnext/accounts/general_ledger.py — make_reverse_gl_entries, set_as_cancel, make_entry, check_freezing_date, validate_against_pcv
erpnext/accounts/utils.py — create_payment_ledger_entry, delink_original_entry, is_immutable_ledger_enabled

## rules

MUST expect `make_reverse_gl_entries` to read the voucher's GL rows with `is_cancelled` 0 under a row lock when no rows are handed in, and to write the Payment Ledger reversal before any GL row.
MUST expect, with the Immutable Ledger setting off, the original GL rows to be set `is_cancelled` 1 in place and a mirror row with debit and credit swapped, remark `On cancellation of <voucher>` and `is_cancelled` 1 to be submitted for each.
MUST expect, with the setting on, the original rows to stay `is_cancelled` 0 and each mirror row to carry `is_cancelled` 0 and a posting date of the cancel request or today, so both sides show in every report.
MUST expect the freezing-date and closing-voucher checks to use the passed posting date, else the original posting date, with the setting off, and the cancel date with it on.
MUST expect the Payment Ledger reversal to set `delinked` 1 on the original rows with the setting off, and to post live negative rows dated today with it on.
MUST expect a mirror row whose four amounts are all zero to be skipped.
MUST correct a posted voucher by cancelling and amending it, or by a Repost Accounting Ledger, and NEVER by an update to GL Entry or Payment Ledger Entry rows, because the outstanding, balance and report queries read those rows as written.
MUST expect `partial_cancel`, used by advances in a separate account, to cancel only the rows that match on voucher detail and against voucher.

## values

setting: Accounts Settings `enable_immutable_ledger`
off: originals `is_cancelled` 1, mirrors `is_cancelled` 1, original posting date
on: originals untouched, mirrors `is_cancelled` 0, posting date of the cancel
mirror remark: `On cancellation of <voucher_no>`
payment ledger off: originals `delinked` 1
payment ledger on: new rows `delinked` 0, dated today

## how

With the setting off, a cancelled voucher disappears from every report that filters `is_cancelled = 0`, because both its rows and their mirrors carry the flag; the ledger keeps the history but the reports stop seeing it. With the setting on, nothing is hidden: the original period keeps its rows and the reversal lands in the period of the cancel, which is what a locked prior period needs and what surprises a reader comparing two runs of the same report.
