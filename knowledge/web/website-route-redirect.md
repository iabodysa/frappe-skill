---
name: website-route-redirect
description: A visited path is redirected before any renderer runs, from two merged sources — the website_redirects hook and Website Settings' route_redirects rows — and the match is cached by path, so an edited redirect needs that cache cleared.
triggers: ["resolve_redirect", "website_redirects", "route_redirects", "redirect route", "route redirect", "website redirect", "i edited the redirect and the old page still loads"]
product: frappe
---

# Website route redirect

## paths

frappe/website/path_resolver.py — resolve_redirect
frappe/website/doctype/website_route_redirect/website_route_redirect.json — source, target, redirect_http_status
frappe/website/doctype/website_settings/website_settings.py — route_redirects child table

## rules

MUST expect resolve_redirect to run before any page renderer; a matched path raises frappe.Redirect, so a redirect wins over a Web Form, a has_web_view record and a file at the same path alike.
MUST declare an app-wide, regex-capable redirect via the website_redirects hook — {source, target, redirect_http_status, forward_query_parameters}.
MUST declare a per-site, exact-path redirect as a row on Website Settings' route_redirects child table.
MUST read the match as cached under "website_redirects", keyed by the requested path; the cache is read before either source is consulted, and a negative cache hit (no redirect for this path) also short-circuits without reading the sources.
NEVER expect a newly added or edited Website Route Redirect row to take effect without clearing that cache key.

## values

status default: 301
sources merged, in order: frappe.get_hooks("website_redirects"), then Website Settings.route_redirects
cache key: "website_redirects", hashed by path

## how

resolve_redirect asks the cache for the exact path first; a hit — positive or negative — answers immediately without reading either source. Only a true cache miss falls through to build the full rule list, hook rules first, then every Website Route Redirect row in the same shape, and the first source that matches wins.
