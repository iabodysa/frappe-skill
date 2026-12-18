---
name: gl-entry
description: make_gl_entries writes the Payment Ledger rows before the GL rows, merges rows that share an account and dimensions, and throws when processing leaves a single row, so a voucher never posts one-sided.
triggers: ["make_gl_entries", "gl entry building", "process_gl_map", "merge_similar_entries", "save_entries", "general ledger entries created", "Incorrect number of General Ledger Entries found", "why are two gl rows merged into one", "accounting dimension offsetting entry", "gl entry budget validation", "where are gl entries created on submit", "accounting period closed error on submit", "freezing date gl entry"]
product: erpnext
---

# GL Entry building

## paths

erpnext/accounts/general_ledger.py — make_gl_entries, process_gl_map, distribute_gl_based_on_cost_center_allocation, merge_similar_entries, get_merge_properties, get_merge_key, make_acc_dimensions_offsetting_entry, validate_accounting_period, validate_disabled_accounts, save_entries, make_entry, check_freezing_date, validate_against_pcv
erpnext/accounts/utils.py — create_payment_ledger_entry

## rules

MUST expect `make_gl_entries` with `cancel` false to run, in order: budget validation, the accounting-dimension offsetting rows, the accounting-period check, the disabled-account check, `process_gl_map`, then the Payment Ledger rows, then `save_entries`.
MUST expect `process_gl_map` to split a row across a cost-center allocation first and then to merge every row whose merge key matches — account, cost center, party type and party, voucher detail, against voucher, project, finance book, voucher, advance voucher and each accounting dimension — summing debit and credit in all three currencies.
MUST set `_skip_merge` on a row that must post on its own line, because a row without it is folded into an earlier row with the same key.
MUST expect a map that processes down to one row to throw `Incorrect number of General Ledger Entries found`, and an empty map to post nothing.
MUST expect `create_payment_ledger_entry` to run before `save_entries`, so a GL validation that throws later rolls back Payment Ledger rows written in the same transaction.
MUST expect `save_entries` to balance debit and credit, check the freezing date and the Period Closing Voucher date, and submit one GL Entry per row through `make_entry`.
MUST expect a Period Closing Voucher to skip budget validation, the Payment Ledger rows and the closing-date check.
MUST expect `make_gl_entries` with `cancel` true to hand the map to `make_reverse_gl_entries` and to run none of the posting checks above.

## values

posting order: budget, dimension offsetting, accounting period, disabled accounts, process_gl_map, payment ledger, save_entries
merge key: account, cost_center, party, party_type, voucher_detail_no, against_voucher, against_voucher_type, project, finance_book, voucher_no, advance_voucher_type, advance_voucher_no, accounting dimensions
merge: same merge key, debit and credit summed, `_skip_merge` exempts a row
one row after processing: throws
GL row writer: `make_entry`, one submitted GL Entry per row
cancel: `make_reverse_gl_entries`

## how

The map a controller builds is not what lands. Rows are split by cost-center allocation, offset per accounting dimension and merged by key before anything is written, so a voucher that built six rows can post three. Debug a posting by printing the map after `process_gl_map`, not the one the controller returned.

The Payment Ledger is written first and in the same transaction, so a GL failure leaves no orphan Payment Ledger rows; the two ledgers either both carry a voucher or neither does.
