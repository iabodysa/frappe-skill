---
name: missing-document-403
description: A request for a record that does not exist answers 403 with "No permission for <DocType>" instead of 404 when the caller holds no read on that DocType, so an unknown Desk page route looks like a missing role.
triggers: ["handle_does_not_exist_error", "check_doctype_permission", "DoesNotExistError", "No permission for Page", "No read permission for Page", "getpage 403", "missing page gives 403", "403 instead of 404", "not found shows as not permitted", "permission popup for a page that does not exist", "user gets no permission on an old bookmark", "stale shortcut shows not permitted", "desk route does not exist", "which role is missing for this page"]
product: frappe
---

# A missing document answered as 403

## paths

frappe/permissions.py — handle_does_not_exist_error, check_doctype_permission
frappe/app.py — handle_exception
frappe/model/document.py — load_from_db
frappe/exceptions.py — DoesNotExistError, PermissionError
frappe/desk/desk_page.py — get, getpage
frappe/public/js/frappe/views/pageview.js — with_page

## rules

MUST expect `handle_exception` to swap a DoesNotExistError for a PermissionError when the error names a DocType the caller cannot read; `handle_does_not_exist_error` runs `check_doctype_permission` on that DocType and hands the handler the refusal in place of the original error.
MUST read a 403 carrying "No permission for <DocType>" as two possible facts — the record is absent, or it exists and is refused — and MUST settle which with `frappe.db.exists` under Administrator before touching a role.
NEVER grant a role to clear such a 403 before the record is shown to exist; the grant turns the answer into a 404 and fixes nothing.
MUST expect a Desk route that the client loads as a Page to arrive here: `with_page` calls `getpage`, `get` loads the Page by name, the load raises DoesNotExistError naming Page, and a user with no read on Page sees the permission popup.
MUST look for the stale shortcut, bookmark or app tile that still names the route, and MUST fix the link, where the record is absent.
MUST expect the swap only for an error that carries `doctype`; a DoesNotExistError raised without it stays a 404.
MUST expect a share on some other record of that DocType not to count, because the check ignores share permissions.

## values

record absent, caller reads the DocType: 404
record absent, caller cannot read the DocType: 403, message "No permission for <DocType>"
record present, Page roles refuse: 403, message "No read permission for Page <title>"
error without a doctype: 404

## how

The swap exists so a caller without access cannot learn which names exist by watching for 404. Its
cost is that the two refusals become one message, and the message names a permission — so the
reader goes looking for a role when the fact is that nothing is there.

Ask first whether the record exists, as a user who can see it. Only an existing record makes the
403 a permission question. For a Desk route the usual source is a link that outlived its target:
an app tile, a workspace shortcut or a personal bookmark that still names a page or workspace
removed in an earlier release.
