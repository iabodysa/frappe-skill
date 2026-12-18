---
name: realtime
description: Every onDocUpdate call adds a list_update listener that nothing removes, and a resource built with realtime but no app socket silently stays non-realtime.
triggers: ["createDocumentResource", "createListResource", "initSocket", "install", "socket updates repeat", "onDocUpdate listener not removed", "the same list reloads five times every time one record changes", "why does my page fetch the same data over and over after a live update", "the network tab is flooded with duplicate requests whenever someone edits a record", "requests keep firing for a page i already navigated away from", "the app gets slower the more times i open and close the same screen", "how do i stop background refreshes coming from a screen that is already closed", "the list never updates when someone else changes a record", "live updates worked on the first load and stopped after part of the app reloaded", "why do i get no live updates and no error either", "two browser tabs open and only one of them gets live updates"]
product: frappe-ui
verified_version: "1.1.0"
---

# onDocUpdate

## paths

src/resources/realtime.ts — onDocUpdate, subscribe, subscribed
src/resources/socketAccess.ts — readSocket
src/resources/documentResource.js — createDocumentResource
src/resources/listResource.js — createListResource
src/utils/plugin.ts — removedOptions, install

## rules

MUST expect `onDocUpdate` to call `socket.on('list_update', ...)` on every invocation, with no check and no matching removal, and MUST expect the file to export nothing that unsubscribes.
MUST expect a resource built with `realtime` to call it once per construction, so each rebuild of the same logical resource adds one more live listener bound to the socket.
MUST expect one realtime update to trigger the resource's refetch once per accumulated listener, and MUST expect those listeners to keep firing for the life of the socket after the component is gone.
MUST give a realtime resource a stable `cache` key so the constructor returns the cached object instead of building another.
MUST expect `subscribed` to be a map from socket to its doctypes, so each socket sends its own `doctype_subscribe`, and every subscribed doctype to be sent again on each `connect`.
MUST provide the socket yourself as `$socket`, because the plugin no longer builds one and `initSocket` is gone.
MUST expect `realtime: true` with no `$socket` to build a plain resource with no listener and no message, because `readSocket` swallows the plugin's throwing accessor.
MUST read a resource that never refetches on a realtime update first as a missing `$socket`, then as a listener that the payload's doctype did not match.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to key `subscribed` on doctype alone there, so a second socket never joins a room the first socket already joined.

## values

event: `list_update`, matched on the payload's doctype
callback argument: the document name
emit: `doctype_subscribe` with the doctype, once per socket and again on each connect
dedup map: `subscribed`, a WeakMap from socket to a set of doctypes
socket source: `$socket` on the component, read by `readSocket`, undefined when absent
removal: none

## how

Registration and subscription are two steps and only one of them is deduplicated. Repeating the subscription would be harmless; repeating the listener is what multiplies the refetches. So the cost grows with how often the resource is rebuilt, and the fix belongs at construction — a stable cache key — rather than at teardown, because there is no teardown to write.

The quiet failure moved. A missing socket used to crash on the first `on`; now the resource is built without one and says nothing, so a screen that never updates live is first a question of whether the app provided `$socket` at all.
