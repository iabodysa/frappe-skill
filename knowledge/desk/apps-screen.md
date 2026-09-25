---
name: apps-screen
description: get_apps filters the /apps screen by setup-wizard completion and the add_to_apps_screen hook's own has_permission callback, dropping any app whose callback raises rather than failing the screen.
triggers: ["add_to_apps_screen", "get_apps", "apps screen", "app icon missing from apps screen"]
product: frappe
---

# Apps screen

## paths

frappe/hooks.py — add_to_apps_screen
frappe/apps.py — get_apps, get_route

## rules

MUST declare an app's tile via the add_to_apps_screen hook — name, logo, title, route, has_permission.
MUST expect get_apps to skip an app entirely when the app has not completed its setup wizard (and does not declare it unneeded) and the user lacks the System Manager role, before add_to_apps_screen is even read.
MUST expect frappe itself to be skipped unconditionally in the returned list.
MUST expect a has_permission callback that raises to drop that app silently from the list — get_apps logs the error and continues rather than failing the whole screen.
MUST expect get_route to fall back to "/apps" whenever the app is not installed, declares no add_to_apps_screen entry for itself, or that entry carries no route.
