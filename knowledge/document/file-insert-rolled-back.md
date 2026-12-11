---
name: file-insert-rolled-back
description: A File inserted with content inside a transaction that is then rolled back has its written blob removed from disk by the framework, so a rollback-only probe that attaches files leaves no orphan under private/files.
product: frappe
---

# File insert rolled back

## paths

frappe/core/doctype/file/file.py — File.before_insert, File.on_rollback, File._delete_file_on_disk, File.save_file
frappe/database/database.py — after_rollback

## rules

MUST expect `frappe.db.rollback()` to remove the blob a File insert wrote in the same transaction.
MUST expect a File rename inside a rolled-back transaction to move the blob back.
NEVER add an `os.remove` cleanup after a rollback-only probe that inserted File rows; the framework already ran it.

## how

On insert with content, File writes the blob, sets `flags.new_file` and registers `on_rollback` with
`frappe.db.after_rollback`. A rollback runs that hook, which deletes the blob on disk when the insert
flag is set, or restores the original content or path for an update or a move. A commit clears the
hook queue, so only rolled-back writes are undone.
