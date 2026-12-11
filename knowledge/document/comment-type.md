---
name: comment-type
description: add_comment defaults to comment_type Comment, the one type the timeline shows as a person's comment and the parent's _comments list counts, and changing a saved row away from Comment leaves its name in that list until remove_comment_from_cache is called.
triggers: ["comment_type", "comment_type Info", "add_comment", "update_comment_in_doc", "remove_comment_from_cache", "update_comments_in_parent", "_comments", "info_logs", "comment count in list view is wrong", "system text shows as a user comment", "machine comments in the timeline", "automated note shows as a comment", "convert comment to info", "comment count did not go down", "stale _comments cache", "which comment type for a script"]
product: frappe
---

# Comment type

## paths

frappe/model/document.py — add_comment
frappe/core/doctype/comment/comment.py — Comment, notify_change, remove_comment_from_cache, update_comment_in_doc, get_comments_from_parent, update_comments_in_parent
frappe/desk/form/load.py — add_comments

## rules

MUST pass a `comment_type` to `add_comment` from every automated writer; the default is `Comment`.
MUST expect a `Comment` row to be rendered through markdown into `docinfo.comments`, pushed live under the `comments` key, and added to the parent's `_comments` list that feeds the list view count; `Info`, `Edit` and `Label` rows go to `info_logs` and are never counted.
MUST write text a program produced as `Info`, so the timeline and the comment count show only what a person wrote. — policy, not a source read
MUST expect a save that changes a row's type away from `Comment` to leave its name in the parent's `_comments`; `update_comment_in_doc` returns for every other type before it reads the list, and nothing on that path removes an entry.
MUST call `remove_comment_from_cache()` on the row after its type is changed, by a save or by `frappe.db.set_value`, or the list view keeps counting it.
MUST expect `_comments` to hold names only, keep the last 100, and be written with `update_modified=False`.
NEVER read `_comments` as the comments of a document; it is a count cache, and the rows are in `tabComment`.

## values

default type: `Comment`
counted in `_comments`: type `Comment` with content, and Communications
live key by type: `Comment` comments, `Like` like_logs, `Assigned` and `Assignment Completed` assignment_logs, `Attachment` and `Attachment Removed` attachment_logs, every other type none
docinfo bucket: `Comment` comments, `Info` `Edit` `Label` info_logs, `Shared` `Unshared` shared, `Like` like_logs
removed from `_comments` by: on_trash, or a direct call to remove_comment_from_cache

## how

The type decides which of two things a row is. `Comment` is speech: it is formatted, announced,
and counted. Every other type is a log line the timeline shows without counting. A writer that
never names a type is filed as speech, and a document a script touches daily then reads as a
document people keep discussing.

The count lives on the parent row, not in a query, and it is maintained on one path only — a
`Comment`-typed row being saved adds its name, and a row being deleted removes it. A row that
stops being a `Comment` takes neither path, so the correction has to remove the name by hand in
the same step that changes the type.
