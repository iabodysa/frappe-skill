---
name: router-push-state
description: In v16 frappe.router.push_state routes at once and strip_prefix removes only a leading "desk/", so a hand-written "/app/<page>" becomes route ["app","<page>"] and the desk answers Page app not found; build desk URLs with frappe.router.make_url.
product: frappe
---

# Router push_state

## paths

frappe/public/js/frappe/router.js — push_state, strip_prefix, make_url, is_app_route

## rules

MUST build every desk URL a page pushes with frappe.router.make_url, which prefixes "/desk/".
NEVER pass a literal "/app/<page>" to frappe.router.push_state; push_state calls route() at once and strip_prefix never strips "app/", so the route resolves to a page named app.
MUST expect a full page load of "/app/<x>" to still work, because the server redirects it; only the in-page push_state path breaks.
