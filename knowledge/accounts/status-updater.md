---
name: status-updater
description: per_billed, per_delivered and per_received are recomputed on every submit and cancel as a sum over all submitted source rows, never incremented, and the document status is then the last rule in status_map whose condition holds.
triggers: ["per_billed", "per_delivered", "per_received", "status updater", "update_qty", "status_map", "sales order status to bill", "purchase order status not completed", "billed percentage wrong", "delivered qty wrong on sales order", "over billing allowance", "OverAllowanceError", "update_prevdoc_status", "set_status erpnext"]
product: erpnext
---

# Status updater

## paths

erpnext/controllers/status_updater.py — StatusUpdater, status_map, update_prevdoc_status, set_status, get_status, validate_qty, limits_crossed_error, update_qty, _update_children, _update_percent_field_in_targets, OverAllowanceError

## rules

MUST expect `update_qty` to walk the controller's `status_updater` list and, for each target row, to set the target field to the sum of the source field over all source rows with `docstatus` 1, including the current document on submit and excluding it on cancel.
MUST read a wrong billed or delivered quantity as a wrong set of submitted source rows, because the value is re-summed from them and never carried forward.
MUST expect the percentage on the target parent to be recomputed from the child quantities when the updater entry names a percent join field.
MUST expect `validate_qty` to compare the new quantity against the target's quantity plus the allowance and to throw `OverAllowanceError` through `limits_crossed_error` when it is crossed.
MUST expect `get_status` to walk the `status_map` rules for the doctype from the end and to return the first that holds, so a later rule in the list outranks an earlier one, and `set_status` to add a Label comment when the status changes.
MUST change a status by changing the fields its rule reads, because a status written directly is replaced the next time `set_status` runs.

## values

recompute: sum of source field over submitted source rows
on submit: current document included
on cancel: current document excluded
status rules: `status_map[doctype]`, list of status and `eval:` condition
over-limit error: `OverAllowanceError`
percent fields: `per_billed`, `per_delivered`, `per_received`, `per_returned`

## how

The percentages look like counters and are not. Each submit and cancel re-sums what every submitted downstream document says, so a percentage that is wrong today stays wrong only while a wrong downstream row is submitted; cancel or amend that row and the next update corrects the source without touching it. The status is derived the same way, from the percentages, so the fix for a stuck status is always one of the numbers its rule reads.
