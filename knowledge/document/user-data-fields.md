---
name: user-data-fields
description: A DocType is discoverable by Personal Data Deletion and Download Request only through the user_data_fields hook; nothing else finds it.
triggers: ["user_data_fields", "redact_fields", "personal data deletion", "personal data download"]
product: frappe
---

# User data fields

## paths

frappe/hooks.py — user_data_fields
frappe/website/doctype/personal_data_deletion_request/personal_data_deletion_request.py — full_match_privacy_docs, partial_privacy_docs, trigger_data_deletion
frappe/website/doctype/personal_data_download_request/personal_data_download_request.py — get_user_data

## rules

MUST add a DocType to the user_data_fields hook to make it discoverable by Personal Data Deletion and Download Request; nothing else finds it.
MUST expect an entry with redact_fields to blank only those named fields on deletion; one without redact_fields (or carrying partial: true) is instead filtered by filter_by, defaulting to owner, for export and redaction alike.
MUST read strict: true as marking a full-match doc for the deletion flow.

## values

hook shape: {doctype, filter_by (default "owner"), redact_fields, partial, strict}
full-match set: entries carrying redact_fields
partial set: entries carrying partial, or carrying no redact_fields at all
