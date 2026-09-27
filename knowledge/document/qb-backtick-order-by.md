---
name: qb-backtick-order-by
description: The v16 query builder refuses order_by, group_by and fields written with a bare backticked field such as "`read` asc" and throws "Order By has invalid backtick notation"; write the plain field name, or the full `tabDocType`.`field` form.
product: frappe
---

# Query builder backtick notation

## paths

frappe/database/query.py — Engine, the backtick check that raises "{0} has invalid backtick notation: {1}", and the filter check that raises "Filter fields have invalid backtick notation: {0}"

## rules

MUST write order_by as "read asc", never "`read` asc", in frappe.get_all, frappe.get_list and frappe.qb.get_query.
MUST expect a backticked field to pass only as `tabDocType`.`field`; any other backticked form throws before the query runs.
MUST sweep an app for backticked order_by, group_by, fields and filters when moving it to v16, because each one throws at call time and a caller that catches the error shows an empty list.
