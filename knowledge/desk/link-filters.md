---
name: link-filters
description: link_filters sends an "=" filter whose source is empty to the query unchanged and the query reads it as IS NULL OR empty, so it cannot replace a set_query that drops the filter while the source field is empty.
triggers: ["apply_link_field_filters", "parse_filters", "prepare_filter_condition", "search_widget", "link_filters", "set_query", "get_query", "link field filter", "filter a link field by another field", "link filter empty value", "replace set_query with link_filters", "the dropdown shows nothing until the other field is filled", "the link dropdown only lists records with an empty field", "why does the link filter hide every option when the parent field is blank"]
product: frappe
---

# Link filters

## paths

frappe/public/js/frappe/form/controls/link.js — apply_link_field_filters, parse_filters
frappe/desk/search.py — search_widget
frappe/model/db_query.py — prepare_filter_condition
frappe/model/base_document.py — get_invalid_links
frappe/client.py — validate_link_and_fetch

## rules

MUST expect a link_filters row whose `eval:` value resolves empty to reach the query as `["=", ""]`, because parse_filters copies every row into the filters with no test on the value.
MUST expect that filter to match only rows whose column is NULL or empty, because prepare_filter_condition keeps the plain comparison only for a truthy value and writes `( column is NULL OR column = '' )` when the value equals the empty fallback.
MUST keep a set_query in the form script where the dropdown has to list every row while the source field is empty; link_filters has no branch that drops a filter.
NEVER read link_filters as a server rule; no file under frappe/model reads the property, so a Link value written outside the Link control's search is not checked against it.
MUST expect get_invalid_links to check only existence and cancellation, so a REST insert or update stores a Link value its link_filters exclude; only the desk control's validate_link_and_fetch call carries the filters.

## values

empty source with "=": ( column is NULL OR column = '' )
truthy source with "=": column = value, no fallback
value forms: a literal, or eval:<expression> over doc, parent and frappe
applied by: the Link control's search arguments, through search_widget and frappe.get_list

## how

link_filters is a JSON copy of a filter list the Link control merges into its search arguments. Two
places decide what an empty source means, and neither asks whether the filter still applies:
parse_filters passes the empty value through, and prepare_filter_condition gives an empty "=" the
meaning "column is NULL or empty". The dropdown then lists only rows whose column is blank until the
source field is filled, which is the opposite of a set_query that returns no filter on an empty source.
