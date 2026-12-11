---
name: delete-doc
description: force does not narrow the link check delete_doc runs before removing a row, it skips the call to check_if_doc_is_linked and check_if_doc_is_dynamically_linked entirely, so a forced delete can leave live references pointing at a name that no longer exists.
triggers: ["delete_doc", "check_if_doc_is_linked", "check_if_doc_is_dynamically_linked", "Standard DocType can not be deleted.", "This document can not be deleted right now as it", "delete a linked document", "force delete bypasses link check", "i removed a record and now other records point at something that no longer exists", "forcing the delete did not warn me that something was still using it", "why did it let me delete a record that other records still reference", "links are broken all over the place after i removed one record", "the delete refused at first and after i forced it everything broke", "nothing told me the record was still in use and now half the list is broken", "opening a record shows a link to a name that is not there anymore", "how do i check what is still using a record before i remove it", "the reference field is still holding the name of something i deleted", "clicking the link on the form goes to a record that does not open"]
product: frappe
---

# delete_doc and force

## paths

frappe/model/delete_doc.py — delete_doc, check_if_doc_is_linked, check_if_doc_is_dynamically_linked, delete_dynamic_links
frappe/utils/background_jobs.py — _check_queue_size

## rules

MUST expect `force=1` to skip `check_if_doc_is_linked` and `check_if_doc_is_dynamically_linked` outright, because both calls sit inside one `if not force:` block.
NEVER read `force` as asking the link check to run and then waiving what it finds; the check itself never executes.
MUST expect a forced delete to leave any live Link or Dynamic Link field pointing at the deleted name, since nothing after the skipped block re-checks or clears them.
MUST propose a deletion on a Frappe site only through `frappe.delete_doc` or list-view bulk delete, and NEVER through `frappe.db.delete` or raw `DELETE`, so link checks, hooks and dynamic-link cleanup run.
MUST expect every `delete_doc` of a real row to enqueue `delete_dynamic_links` after commit, and MUST expect it to run inline only under `frappe.in_test`.
MUST pace a mass delete or raise `max_queued_jobs` for its duration, because `_check_queue_size` throws `QueueOverloaded` once the queue holds `max_queued_jobs` (default constant) plus fifty per site on the bench.
MUST wrap a bulk script's loop in `frappe.flags.in_test = True`, restore it in `finally`, and call `frappe.clear_cache()` once, when the owner wants no queued jobs.
NEVER send a production delete as an owner shell line; hand it to the session that owns production as one ready command on its own line, with the expected pass line after it.
MUST propose a deletion on a Frappe site only through `frappe.delete_doc` or list-view bulk delete, and NEVER through `frappe.db.delete` or raw `DELETE`, so link checks, hooks and dynamic-link cleanup run.
MUST expect every `delete_doc` of a real row to enqueue `delete_dynamic_links` after commit, and MUST expect it to run inline only under `frappe.in_test`.
MUST pace a mass delete or raise `max_queued_jobs` for its duration, because `_check_queue_size` throws `QueueOverloaded` once the queue holds `max_queued_jobs` (constant 500 when unset) plus fifty per site on the bench.
MUST wrap a bulk script's loop in `frappe.flags.in_test = True`, restore it in `finally`, and call `frappe.clear_cache()` once, when no queued jobs are wanted.
NEVER send a production delete as an owner shell line; hand it to the session that owns production as one ready command on its own line, with the expected pass line after it.

## how

`force` never inspects what the link checks would find, because both calls sit inside an `if not force:` block that is not entered at all. Deleting with `force=1` while another document still links to the row neither reports that link nor clears it: the row goes and every Link and Dynamic Link field pointing at it keeps the name that no longer resolves.
