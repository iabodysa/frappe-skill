---
name: instalment-schedule
description: No shipped primitive builds a duration-driven instalment list up front; a Payment Terms Template yields one schedule row per template term, and Subscription and Auto Repeat create one document per period through the scheduler.
triggers: ["get_payment_terms", "get_payment_term_details", "generate_invoices_till_date", "create_invoice", "create_subscription_process", "scheduler_events", "Payment Terms Template", "Payment Schedule", "Subscription", "instalment", "installment plan", "instalment schedule from a duration", "split a contract into monthly instalments", "generate every instalment when the contract is created", "can payment terms build a schedule from start and end dates", "does subscription create all the invoices in advance"]
product: erpnext
---

# Instalment schedule

## paths

erpnext/controllers/accounts_controller.py — get_payment_terms, get_payment_term_details
erpnext/accounts/doctype/subscription/subscription.py — generate_invoices_till_date, process, create_invoice
erpnext/accounts/doctype/process_subscription/process_subscription.py — create_subscription_process
erpnext/hooks.py — scheduler_events

## rules

MUST expect a Payment Terms Template to yield exactly one payment schedule row per row of its terms table, because get_payment_terms loops over the template's terms and appends one row each; the template fixes the instalment count, never a duration.
MUST expect Subscription to create one invoice per elapsed billing period, because create_subscription_process runs from daily_maintenance and generate_invoices_till_date bills only periods whose trigger date has passed; no future invoice exists before its period arrives.
MUST expect Auto Repeat to create one copy of its reference document per cadence from the scheduler, never a list up front.
MUST read an instalment list that has to exist in full the day its duration is known as a behaviour none of the three ships.

## values

Payment Terms Template: one schedule row per template term, count fixed by the template
Subscription: one invoice per elapsed period, daily_maintenance
Auto Repeat: one document per cadence, daily_maintenance
duration-driven list up front: no shipped primitive

## how

All three answer a different question from "how many instalments does this duration make". A Payment
Terms Template splits one invoice's total into the rows the template already lists. Subscription and
Auto Repeat produce the next document when its period arrives, so the list only ever exists up to
today. A schedule whose rows must all exist from the start is therefore the app's own record.
