---
name: gravatar
description: Frappe writes no Gravatar URL any more, but old ones stay on User.user_image and Contact.image until a System Manager answers a boot prompt, and Delete empties them in one bulk UPDATE on the long queue that writes no Version, runs no hook and keeps modified.
triggers: ["gravatar", "Gravatar URL", "legacy_gravatar_cleanup", "should_show_gravatar_deletion_prompt", "has_gravatar_image_urls", "submit_gravatar_deletion_prompt", "delete_gravatar_image_urls", "skip_gravatar_deletion_prompt", "skip_gravatar_deletion_prompt_if_no_urls", "show_gravatar_deletion_prompt", "delete_legacy_gravatar_image_urls", "maybe_show_legacy_gravatar_cleanup_prompt", "has_gravatar", "get_gravatar", "get_gravatar_url", "get_identicon", "Delete Gravatar URLs", "Keep Gravatar URLs", "Gravatar URL deletion has been queued", "user_image", "Contact image", "Lead image", "avatar", "secure.gravatar.com", "every system manager is asked to delete gravatar urls", "the profile pictures vanished and there is no version history", "the user image was emptied but modified did not change", "i pressed confirm on delete and the pictures are still there", "the gravatar dialog keeps coming back after i closed it", "one admin pressed keep and the dialog stopped for everyone", "the avatar helper returns an empty string in a server script"]
product: frappe
---

# Legacy Gravatar URLs

## paths

frappe/utils/legacy_gravatar_cleanup.py — get_gravatar_image_fields, should_show_gravatar_deletion_prompt, has_gravatar_image_urls, skip_gravatar_deletion_prompt_if_no_urls, submit_gravatar_deletion_prompt, delete_gravatar_image_urls
frappe/sessions.py — get
frappe/public/js/frappe/legacy_gravatar_cleanup.js — frappe.ui.maybe_show_legacy_gravatar_cleanup_prompt
frappe/patches/v15_0/skip_gravatar_deletion_prompt_if_no_urls.py — execute
frappe/database/database.py — Database.set_value
frappe/deprecation_dumpster.py — has_gravatar, get_gravatar_url, get_gravatar
frappe/utils/safe_exec.py — get_safe_globals

## rules

MUST read every Gravatar URL on a site as data stored before Gravatar support was removed: has_gravatar and get_gravatar_url are deprecated stubs that return an empty string and get_gravatar returns an identicon, so frappe itself writes no new one.
MUST expect `frappe.get_gravatar` inside safe_exec code such as a Server Script to return an empty string, because the safe globals bind that name to get_gravatar_url, while Python calling frappe.utils.get_gravatar receives an identicon; MUST call `frappe.get_identicon` there for an image.
MUST read the cleanup's reach as User.user_image, Contact.image, and Lead.image only when erpnext is installed; a Gravatar URL in any other image field is neither detected by the prompt nor emptied by Delete.
MUST read the match as the SQL pattern `%gravatar.com%`, a substring anywhere in the value, so every host under gravatar.com and any value that merely contains that string is emptied.
MUST take a database backup before choosing Delete: delete_gravatar_image_urls empties each matching value through frappe.db.set_value with filters and update_modified off, one UPDATE per field that writes no Version, runs no controller method, doc event or webhook, keeps `modified`, and leaves nothing on the record to show the value existed.
MUST have a worker on the `long` queue before choosing Delete: Confirm only enqueues the job after commit, deduplicated by job id, and the prompt hides itself while that job is queued, so with no long worker the values stay and nobody is asked again.
MUST read Keep as sitewide: it sets the global default skip_gravatar_deletion_prompt to 1, which hides the prompt from every System Manager and changes no record.
MUST read skip_gravatar_deletion_prompt as written by exactly three things — Keep, the last step of the Delete job, and the migrate patch on a site holding no matching value — so a closed dialog or a job that failed midway brings the prompt back at the next boot while any matching value remains.
MUST read the prompt as recomputed at every boot of a System Manager session and never served from the cached bootinfo: sessions.get sets show_gravatar_deletion_prompt after the cache branch, so each Desk load runs one LIKE existence query per field until the flag is 1.

## values

fields: User.user_image; Contact.image; Lead.image when erpnext is installed
pattern: `%gravatar.com%` through SQL LIKE
shown when: the session holds System Manager, the skip flag is not 1, no deletion job is queued, and a matching value exists
dialog: an Action select, Delete Gravatar URLs or Keep Gravatar URLs, and one primary button, Confirm
endpoint: frappe.utils.legacy_gravatar_cleanup.submit_gravatar_deletion_prompt, POST, System Manager only
Delete: enqueue delete_gravatar_image_urls on `long`, after commit, job id delete_legacy_gravatar_image_urls, deduplicated
write: frappe.db.set_value with filters and update_modified False — one UPDATE per field, no Version, no hooks, modified kept, the whole DocType's document cache cleared
Keep: skip_gravatar_deletion_prompt = 1 as a global default
migrate: the v15_0 patch sets the flag only when no value matches at migrate time

## how

The cleanup is a one-time dialog and not a migration. Migrate settles it only for a site that holds no matching value; a site that holds any keeps asking every System Manager at every Desk load until one of them chooses, and that one choice binds the whole site.

Delete cannot be undone from inside the site. The values go in one UPDATE per field that never loads a document, so the record keeps its modified stamp, gains no Version and fires nothing, and the only trace left is the skip flag. Read the values out first when they are evidence; Keep touches no record and only silences the dialog.
