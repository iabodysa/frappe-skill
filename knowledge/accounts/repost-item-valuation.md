---
name: repost-item-valuation
description: A back-dated stock transaction queues a Repost Item Valuation instead of reposting inline, and the queue drains only from the hourly maintenance job or the fifteen-minute parallel job, inside the configured timeslot.
triggers: ["repost item valuation", "Repost Item Valuation", "repost_entries", "repost_future_sle_and_gle", "backdated stock entry valuation", "stock value wrong after backdated entry", "repost stuck in queued", "repost status failed", "Stock Reposting Settings", "parallel reposting", "restart_reposting", "Cannot cancel as processing of cancelled documents is pending", "stock ledger and gl not matching after backdated entry"]
product: erpnext
---

# Repost Item Valuation

## paths

erpnext/controllers/stock_controller.py — repost_future_sle_and_gle, create_repost_item_valuation_entry, create_item_wise_repost_entries, future_sle_exists
erpnext/stock/doctype/repost_item_valuation/repost_item_valuation.py — RepostItemValuation, on_submit, before_cancel, restart_reposting, repost, repost_entries, run_parallel_reposting, execute_reposting_entry, get_repost_item_valuation_entries, in_configured_timeslot, execute_repost_item_valuation
erpnext/hooks.py — scheduler_events

## rules

MUST expect `repost_future_sle_and_gle` to queue a Repost Item Valuation when a later stock ledger row exists for the item and warehouse, when the queue needs it, or when forced, and to queue nothing for a cancelled voucher that never wrote a stock ledger row.
MUST expect one entry per voucher, or one per item and warehouse when Item Based Reposting is set in Stock Reposting Settings.
MUST expect `on_submit` to repost only inside a test run; outside tests the entry waits in `Queued`.
MUST expect `repost_entries` to run from the `hourly_maintenance` scheduler list and to return at once when parallel reposting is enabled or the time is outside the configured timeslot.
MUST expect `run_parallel_reposting` to run every fifteen minutes only when parallel reposting is enabled, with four workers unless the setting names another number.
MUST expect submitted entries in `Queued` or `In Progress` to be taken oldest posting date and time first.
MUST expect `repost` to set `In Progress` and commit, repost the stock ledger then the GL for the affected vouchers, and set `Completed`; an accounting-only entry reposts only the GL.
MUST expect a timeout, a deadlock or another recoverable error to leave the entry `In Progress` for the next run to retry, and any other error to set `Failed`, log the traceback in `error_log` and mail the stock managers when an outgoing account exists.
MUST restart a `Failed` entry through `restart_reposting`, which resets it to `Queued` and needs write permission.
MUST expect a cancel of the entry to throw while its status is `Queued` or `In Progress`.
MUST read stock balances and stock-account GL for dates after a back-dated entry as provisional while any entry is `Queued` or `In Progress`.

## values

statuses: Queued, In Progress, Completed, Skipped, Failed, Cancelled
hourly job: `repost_entries`, in `hourly_maintenance`
parallel job: `run_parallel_reposting`, cron every fifteen minutes, default 4 workers
gate: Stock Reposting Settings `limit_reposting_timeslot`, `start_time`, `end_time`, `limits_dont_apply_on`
order: posting date and time, then creation, then status
retry: recoverable error leaves `In Progress`
manual start: `execute_repost_item_valuation`, needs write on Repost Item Valuation

## how

A back-dated stock transaction changes the valuation of every later transaction for that item and warehouse, and ERPNext does not redo that work inside the save. It writes a queue row and returns, so the voucher submits quickly and the reports stay wrong until the job runs. When a stock report and the stock account balance disagree, look at the queue first: an entry still `Queued` outside the timeslot, or one that went `Failed`, explains the gap before any data is suspect.
