---
name: jquery-empty-cleandata
description: jQuery empty() and html(string) call cleanData over every descendant, so a node kept in a variable and re-appended after the clear comes back with no handlers; detach() keeps them.
triggers: ["jquery empty", "empty() removes click handlers", "button does nothing after rerender", "controls go dead after first re-render", "cleanData", "detach keeps handlers", "filter bar loses click binding", "page rebuild with $view.empty"]
product: frappe
---

# jQuery empty strips handlers

## paths

frappe/public/js/lib/jquery/jquery.min.js — empty, html, cleanData, detach

## rules

MUST call `.detach()` on every node a render reuses before emptying its container, then append it back.
NEVER re-append a node that sat inside a container cleared by `.empty()` or `.html(<string>)`.
MUST read "button does nothing, no error" after a re-render as a lost-handler fault before reading it as a binding bug.

## how

`empty()` loops over the elements, calls `cleanData` on every descendant of each, then clears the text. `html(<string>)` takes the same cleaning route before writing the string. `cleanData` removes the data and the event handlers jQuery stored on those nodes, so a persistent filter or action bar rebuilt into a cleared body looks intact and no longer responds.

Installed version read: the file under `frappe/public/js/lib/jquery` reports jQuery v2.2.4, not the 3.7 the earlier memory note named; the behaviour is the same in both.
