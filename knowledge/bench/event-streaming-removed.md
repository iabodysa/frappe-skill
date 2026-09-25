---
name: event-streaming-removed
description: A v15 patch deletes every Event Streaming DocType — Event Producer, Event Consumer and their mapping and log doctypes — unless a separate "event_streaming" app is installed, so the feature is absent from a plain v16 site.
triggers: ["event streaming", "Event Producer", "Event Consumer", "Document Type Mapping", "Event Producer Document Type", "Event Sync Log", "remove_event_streaming", "does frappe still have event streaming", "where did event producer go", "event consumer doctype missing after upgrade"]
product: frappe
---

# Event streaming removed

## paths

frappe/patches/v15_0/remove_event_streaming.py — execute

## rules

MUST expect a site migrated through v15 to have no Event Streaming DocTypes at all — Event Producer, Event Consumer, Event Producer Document Type, Event Consumer Document Type, Document Type Mapping, Document Type Field Mapping, Event Producer Last Update, Event Update Log, Event Update Log Consumer, Event Sync Log, and the "Event Streaming" Module Def — because `remove_event_streaming` force-deletes all of them during that migrate.
MUST check `frappe.get_installed_apps()` for an app literally named `event_streaming` before assuming the feature is gone; the patch returns immediately when that app is installed, and only then do the DocTypes survive.
NEVER answer a cross-site document replication question from memory of the old Event Producer/Consumer doctypes; on this bench's apps.txt no `event_streaming` app is installed, so those doctypes do not exist on this site.

## how

Event Streaming shipped in frappe core through v14 and was cut out in v15 into its own app, and the migration is not a deprecation warning — it is an unconditional `force=True` delete of every doctype in the feature the first time a site crosses that patch, gated only by whether the replacement app is already installed.
