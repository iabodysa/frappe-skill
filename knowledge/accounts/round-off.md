---
name: round-off
description: A debit-credit gap at or above one unit of the last decimal and within the allowance becomes a round-off GL row, and the allowance is half a currency unit for most vouchers but only five units of the last decimal for Journal Entry and Payment Entry.
triggers: ["Debit and Credit not equal", "round off gl entry", "process_debit_credit_difference", "make_round_off_gle", "round off account", "debit credit difference allowance", "journal entry not balanced by 0.01", "exchange gain or loss journal entry not balanced", "round off account cost center missing", "invoice posts a round off row"]
product: erpnext
---

# Round-off

## paths

erpnext/accounts/general_ledger.py — process_debit_credit_difference, get_debit_credit_difference, get_debit_credit_allowance, make_round_off_gle, raise_debit_credit_not_equal_error, get_round_off_account_and_cost_center

## rules

MUST expect the precision for the check to be the GL Entry debit field precision in the company's default currency.
MUST expect each row's debit and credit to be rounded to that precision before the totals are compared.
MUST expect a gap above the allowance to throw `Debit and Credit not equal`, except on a Journal Entry whose voucher type is Exchange Gain Or Loss.
MUST expect a gap at or above one unit of the last decimal and within the allowance to be closed by a GL row on the company's round-off account.
MUST expect the allowance to be `5 / 10 ** precision` for Journal Entry and Payment Entry and `0.5` for every other voucher type, so a Sales Invoice absorbs up to half a currency unit into round-off while a Journal Entry throws past five units of the last decimal.
MUST expect the gap to be checked a second time after the round-off row is added, and to throw then if it is still above the allowance.

## values

precision: GL Entry `debit`, company default currency
allowance Journal Entry, Payment Entry: `5 / 10 ** precision`
allowance other vouchers: 0.5
round-off when: gap at least `1 / 10 ** precision` and within allowance
exempt from the throw: Journal Entry with voucher type Exchange Gain Or Loss

## how

A balanced voucher is a voucher whose rounded rows balance, not one whose raw rows do. Line amounts rounded one way and taxes another leave a gap that the round-off row absorbs silently up to half a currency unit on an invoice; on a manual Journal Entry the same gap throws, because a person typed both sides and a gap there is a mistake rather than arithmetic.
