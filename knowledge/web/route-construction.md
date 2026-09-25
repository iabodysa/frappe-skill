---
name: route-construction
description: A website-generator document's route is its DocType route plus a slash plus the slugged title field, or just the slug when the DocType sets no route, and the title field itself falls back from page_title_field to meta.title_field to "title" to "name".
triggers: ["make_route", "scrubbed_title", "get_title_field", "title_field concatenation format", "unique route", "how is a document route built", "why does my record's url use the wrong field"]
product: frappe
---

# Route construction

## paths

frappe/website/website_generator.py — make_route, scrubbed_title, get_title_field, scrub

## rules

MUST expect the route to be "<DocType.route>/<slug>" when the DocType sets a route, and the bare slug alone otherwise; make_route joins them with a literal "/".
MUST expect the slug to come from get_title_field(): the website property page_title_field first, else meta.title_field, else "title" if the DocType has that field, else "name".
MUST expect scrub to run cleanup_page_name then replace every underscore with a hyphen.
MUST expect the final route to be stripped of leading and trailing "/" and "." and truncated to 139 characters.

## values

formula: route = (meta.route + "/" + scrub(cleanup_page_name(title_field_value))) if meta.route else scrub(cleanup_page_name(title_field_value))
title_field fallback order: page_title_field (website properties) -> meta.title_field -> "title" (if the field exists) -> "name"
max route length: 139 characters, stripped of "/." at both ends
