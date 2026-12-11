---
name: role_profile_module_profile
description: A User save with any role profile replaces every role outside the union of its profiles; a Module Profile only blocks modules, hides Workspaces and dashboards of those modules, and never removes a permission.
product: frappe
unverified: "frappe/boot.py:get_sidebar_items absent from boot.py; sidebar logic now in desk/doctype/sidebar/sidebar.py"
---

# Role Profile and Module Profile

## paths

frappe/core/doctype/user/user.py — validate, populate_role_profile_roles, move_role_profile_name_to_role_profiles, sync_role_profile_name, validate_allowed_modules, get_blocked_modules
frappe/core/doctype/role_profile/role_profile.py — on_update, update_all_users
frappe/core/doctype/module_profile/module_profile.py — on_update, update_all_users
frappe/desk/desktop.py — Workspace.__init__, get_workspaces
frappe/utils/modules.py — get_modules_from_all_apps_for_user
frappe/boot.py — load_desktop_data
frappe/patches/v15_0/migrate_role_profile_to_table_multi_select.py — execute

## rules

MUST expect User.save to set roles to exactly the union of role_profiles rows when that table has a row; every other role is dropped with no message.
MUST clear role_profile_name before setting role_profiles by code; a stale value not in the table is appended back as an extra profile.
MUST expect a Role Profile save to re-save every holder in the long queue after commit, and a Module Profile save to re-save only holders that already carry at least one Block Module row.
MUST read a Module Profile as a list of BLOCKED modules; Block Module.module is Data, so a misspelt module is stored without error.
MUST expect clearing module_profile to leave the user's block_modules rows in place.
NEVER read a blocked module as a permission change; roles still open its DocTypes by URL, search and sidebar DocType links.
MUST expect a Workspace Manager to see every Workspace whatever the blocks.
MUST expect patch migrate_role_profile_to_table_multi_select to bulk-insert User Role Profile rows without saving the user, so roles change only on each user's next save.

## values

role_profiles: TableMultiSelect of User Role Profile, several per user
role_profile_name: kept in sync with the first role_profiles row
standard users: Administrator and Guest get role_profiles cleared
hidden by blocks: Workspace list in get_workspaces, Dashboard, Dashboard Chart, Number Card
not hidden by blocks: DocType sidebar items, Workspace page opened by name (checks role-derived allow_modules)

## how

populate_role_profile_roles runs in User.validate before set_system_user; it keeps only roles in the
profile union and appends the missing ones, then remove_disabled_roles drops disabled roles, so a
disabled role in a profile never reaches the user. validate_allowed_modules copies the Module Profile
block list onto the user only while module_profile is set.
