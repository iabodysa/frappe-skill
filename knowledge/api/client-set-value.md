---
name: client-set-value
description: frappe.client.set_value loads the document and runs a full save with no comparison, so a call that changes nothing still rewrites modified and modified_by and runs every hook, while no Version row is written.
triggers: ["frappe.client.set_value", "client set_value", "set_value", "frappe.db.set_value from the browser", "frappe.call set_value", "no-op save", "save with no change bumps modified", "modified changed but nothing changed", "modified_by shows a user who changed nothing", "document shows edited with no version", "no version row after save", "set_value writes empty string for zero", "set_value with value 0", "userscript set_value", "set_value on a child row"]
product: frappe
---

# frappe.client.set_value

## paths

frappe/client.py — set_value
frappe/model/document.py — _save, set_user_and_timestamp, save_version
frappe/core/doctype/version/version.py — update_version_info, set_diff

## rules

MUST expect `frappe.client.set_value` to load the document, apply the sent values and call `doc.save()` without comparing them to what is stored.
MUST expect that save to rewrite `modified` and `modified_by` and to run validate, on_update and every doc event even when each sent value equals the stored one, because `_save` stamps the document before anything looks for a change.
MUST expect no Version row from such a save; `save_version` inserts only where `update_version_info` reports a difference, so the timestamp moves and the history shows nothing.
NEVER read a newer `modified`, or a name in `modified_by`, as proof that a field changed; the proof is a Version row.
MUST make a client that keeps a field in step compare first, send only the fields that differ, and make no call when none differ.
MUST send the fieldname argument as a dict to write `0`, `False`, `None` or an empty value; with a plain fieldname string and a falsy value the method tries to parse the fieldname as JSON, fails, and writes an empty string to that field.
MUST expect a call that names a child table DocType to load and save the parent document, with the parent's hooks.
NEVER pass a default field or a child table system field as the fieldname; the method throws "Cannot edit standard fields".

## values

compares before saving: no
runs: the whole save — permission check, validate, on_update, doc events, notifications
modified, modified_by: rewritten on every call
Version row: only where the diff is non-empty and the DocType tracks changes
falsy value with a string fieldname: writes an empty string
child table DocType: saves the parent
returns: the saved document with field-level read permissions applied

## how

The name reads like the database function and behaves like the Save button. It is the REST face of
a full document save, so its cost and its side effects are those of a person opening the form and
pressing save — including the stamp that says who touched the record last.

The stamp and the history come from two different places. The stamp is written at the top of the
save, unconditionally. The history is written at the end, and only from a real difference. A writer
that calls this on a schedule therefore produces records that look freshly edited by its user with
nothing in the timeline to explain it, and the two signals have to be read together to tell an edit
from an echo.
