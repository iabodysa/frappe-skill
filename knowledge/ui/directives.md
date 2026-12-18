---
name: directives
description: The outside-click directive defines no update hook, so the callback captured at mount keeps running after a re-render passes a new function, and the package exports it as vOnOutsideClick beside vFocus.
triggers: ["vue directive stale closure", "vFocus", "vOnOutsideClick", "visibilityDirective missing", "onOutsideClickDirective not exported", "v-on-outside-click not updating", "the click outside handler is using old values", "my handler keeps seeing the first item in the list", "why does the outside click callback have stale state", "the visible callback never fires", "nothing happens when the element scrolls into view", "how do i stop my callback from going stale after a re-render", "the callback fires with the wrong row inside a loop", "replacing the function on re-render has no effect", "the handler ignores my updated state", "why does clicking outside sometimes do nothing"]
product: frappe-ui
verified_version: "1.1.0"
---

# The directives

## paths

src/directives/onOutsideClick.ts — vOnOutsideClick, beforeMount, unmounted, onDocumentClick, removeHandlerIfPresent, instanceMap
src/directives/focus.ts — vFocus, mounted
src/index.ts — vFocus, vOnOutsideClick

## rules

MUST expect `vOnOutsideClick` to implement `beforeMount` and `unmounted` and nothing else, so the binding is read once, in `beforeMount`, and no later render reaches it.
MUST expect the function captured in the first `beforeMount` to keep running for the element's whole lifetime, with whatever it closed over at that moment.
MUST bind a stable function identity — a method, or a handler held in a ref — and NEVER an inline arrow that closes over changing local state, inside a loop or across a props change.
MUST expect the outside-click directive to attach one document click handler per element, to keep it in a module-level map, to remove any earlier handler for that element first, and to call back only when the event target is neither the element nor inside it.
MUST import the directives by their exported names, `vFocus` and `vOnOutsideClick`, so `<script setup>` registers them as `v-focus` and `v-on-outside-click` without aliasing.
MUST expect no visibility directive at this version; an import of `visibilityDirective` or `onOutsideClickDirective` finds nothing.
MUST expect `vFocus` to act in `mounted` only, so a binding that turns true after mount focuses nothing.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to export `visibilityDirective` and `onOutsideClickDirective` there under those names.

## values

outside-click hooks: beforeMount, unmounted
focus hooks: mounted
missing hook: updated
outside-click callback: the click event
outside-click registry: a module-level map from element to handler
exported names: vFocus, vOnOutsideClick

## how

A directive without an update hook reads its binding once, at mount, so what the binding held when the element appeared is what runs forever. That is invisible in a static template and shows up the moment the expression is an arrow function, because a re-render creates a new closure that nothing reads and the old one keeps answering with stale state.

The rule that avoids it is about identity, not about the directive. Give the binding a value whose reference does not change between renders, and let that stable function read the reactive state when it fires.
