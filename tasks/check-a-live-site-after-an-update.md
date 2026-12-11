# Task — check a live Frappe site after an update

Lines marked policy are owner orders and carry no framework claim.

## Did the desk survive

Does the desk open for real users after the restart?
MUST run `get_bootinfo` as Administrator and two role users per site and GET `/desk` with a session cookie for each, because a login 200 passes while the desk is down.
`knowledge/desk/boot-check-as-role-user.md`

## What an update undoes

Which steps MUST run in the same run as every migrate or `bench update` on a live bench, then be read back?
MUST run these (policy, except where a leaf is named):
- Remove the stray link row from an app's workspace sidebar through a framework save, because migrate restores it.
- Re-apply any owner-approved local patch to an app frontend source file, then `bench build --app <app>`.
- If `bench setup supervisor` or `bench setup redis` ran, run the regeneration check script and keep the node wrapper first on PATH.
- If `bench setup nginx` ran, re-add every hand-written `location` block the generator does not emit.
- Run bench as the service user through a login shell so `/usr/local/sbin` precedes `/usr/local/bin` on PATH, and run requirements without `--python` so node dependencies install.
- Re-read `execute_job` and its `finally` block in `frappe/utils/background_jobs.py` after every framework update. Unverified: the app's own retry-guard patch and its sha pin are not in framework source.
- Re-check telemetry, which an update can reset.
`knowledge/bench/telemetry-and-update-checks.md`

Did the update break a Python dependency?
MUST save `pip check` output to a file before the update and again after it, and MUST report as a regression only a line the after-copy holds and the before-copy lacks, because a conflict that predates the update reads as a deploy failure when no before-copy exists.
MUST report a line both copies hold as baseline, and MUST leave the Python environment unchanged for it.

Does a retired DocType leave a link behind?
MUST make the dangling DocType Link count zero.
`knowledge/document/dangling-doctype-link.md`

Does a removal need a delete?
MUST send it through `delete_doc`, never raw SQL.
`knowledge/document/delete-doc.md`

## Monthly public file check

Which attachments are public?
MUST run on the first of each month, read-only, on the production site:

```
select attached_to_doctype, attached_to_field, count(*) from `tabFile` where is_private = 0 and is_folder = 0 group by attached_to_doctype, attached_to_field
```

MUST read these groups as expected public (policy): Sales Invoice (ZATCA QR and XML, never flipped), Employee image, User user_image and banner_image, unattached web assets, Web Page, Website Slideshow, Website Settings, Company company_logo, Letter Head, Navbar Settings, GP Team, HD Settings, Web Form.
MUST list any other group new since last month to the owner as a probable mistaken tick, and flip it private only on his go.
Source: `is_private`, `attached_to_doctype` and `attached_to_field` are fields of the File DocType in `frappe/core/doctype/file/file.json`.

## Maintenance page and its text

Can the maintenance page carry custom text?
MUST try the translation route first.
`knowledge/web/maintenance-page-text.md`

## Bot instruction text (policy)

Flow Skill, Flow Agent and Knowledge text on any site MUST pass a publish test before upload or edit: no person names, emails, employee IDs, phone numbers, IBANs, iqama numbers, salaries or mailbox source; a person is written as the role he holds.
MUST run these in the upload script and refuse on any hit:
- scan the text for every `User.full_name` and `Employee.employee_name` as a whole name, all its words in order, because a single word of a name is often a common word and a per-word scan refuses every English text; scan for `@`, for ten-digit numbers and for a Saudi IBAN pattern;
- `grep -i -E "quality|gmail|mailbox" <text>` MUST print nothing.
MUST refuse only on a hit inside a line the upload adds or changes, and MUST list a hit in an unchanged live line as a finding without refusing, because a stop on text already live blocks a byte-for-byte sync and removes nothing.
