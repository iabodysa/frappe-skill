---
name: portal-menu
description: The /me sidebar a logged-in visitor sees is built from Portal Settings' standard and custom menu rows plus the portal_menu_items hook, filtered by role, and cached per user until Portal Settings' own save clears it.
triggers: ["get_portal_sidebar_items", "portal_menu_items", "Portal Settings menu", "portal menu", "portal sidebar"]
product: frappe
---

# Portal menu

## paths

frappe/website/utils.py — get_portal_sidebar_items
frappe/website/doctype/portal_settings/portal_settings.py — Portal Settings, menu, custom_menu, hide_standard_menu
frappe/website/doctype/portal_menu_item/portal_menu_item.json — title, route, reference_doctype, role, enabled

## rules

MUST expect get_portal_sidebar_items to read the cache first, keyed by frappe.session.user under "portal_menu_items"; a miss rebuilds and re-caches it.
MUST skip Portal Settings' standard menu rows entirely when hide_standard_menu is set, before role filtering runs.
MUST filter every row — standard, custom, hook-supplied — by role: a row with no role shows to everyone, a row with a role shows only when that role is in frappe.get_roles().
MUST declare an app-wide item via the portal_menu_items hook; get_portal_sidebar_items force-sets enabled=1 on every hook row before merging it in.
NEVER expect a Portal Settings edit to reach a visitor already holding a cached sidebar; the cache is per-user.

## values

sources merged, in order: standard menu, then custom menu, then the portal_menu_items hook
cache key: "portal_menu_items", per frappe.session.user
row shape: title, route, reference_doctype, role, enabled
