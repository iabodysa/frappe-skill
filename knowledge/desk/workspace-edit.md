---
name: workspace-edit
description: update_page and the rename it triggers both save with ignore_permissions=True, so the two role checks at the top of update_page are the entire permission gate on editing or renaming a Workspace, not a supplement to DocPerm.
triggers: ["update_page", "Workspace.before_rename", "is_workspace_manager", "rename a workspace", "workspace rename", "edit a workspace icon", "who can rename a workspace", "does renaming a workspace check permission", "need workspace manager role to edit public workspaces", "you need to be workspace manager to rename this document"]
product: frappe
---

# Workspace edit

## paths

frappe/desk/doctype/workspace/workspace.py — update_page, Workspace.before_rename, is_workspace_manager

## rules

MUST read the two `is_workspace_manager` checks at the top of `update_page` as the ONLY permission gate on editing a Workspace's title, icon, indicator_color or parent; every field is set after both checks pass, so no field — icon included — is set before the checks run and none is exempt from them.
MUST expect `update_page` to call `doc.save(ignore_permissions=True)` and, on a rename, `rename_doc(..., ignore_permissions=True)`; standard DocPerm plays no role in this call, so a gap in `update_page`'s own checks has no DocPerm fallback behind it.
MUST expect the same role, Workspace Manager, to gate a plain rename too: `Workspace.before_rename` throws unless the workspace is private, `disable_saving_as_public()` is set, or the caller is a Workspace Manager.
MUST expect editing a PRIVATE workspace owned by someone else to require Workspace Manager as well; `update_page`'s second branch throws `frappe.PermissionError` when `for_user` is not the current session user and the caller is not a Workspace Manager.

## how

`update_page` reads as an ordinary whitelisted method with a permission check, but the check is not layered on top of frappe's normal document permission system — it replaces it. Both the parent save and every child-page save and rename that follow run with `ignore_permissions=True`, so the two `if` guards at the top are not a first line of defense, they are the only one.
