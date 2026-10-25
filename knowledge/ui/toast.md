---
name: toast
description: toast() pushes a reactive row onto a module-level ref that only the exported Toasts renderer reads, and nothing mounts that renderer automatically.
triggers: ["toast", "Toasts", "frappe-ui toast", "toast.create", "ToastProvider", "FrappeUIProvider", "nothing pops up when i show a message", "my message never appears anywhere on the screen", "there is no ToastProvider in this version", "how do i show a toast in frappe-ui", "the toast never auto closes", "the toast closes immediately"]
product: frappe-ui
verified_version: "0.1.105"
---

# Toast

## paths

src/components/toast.js — toast, Toasts
src/components/Toast.vue — timeout, mounted
src/index.js — Toast, toast, Toasts

## rules

MUST read `toast.create`, `ToastProvider` and `FrappeUIProvider` as names from a newer frappe-ui release; the installed package exports a plain function, `toast(options)`, and a renderer component, `Toasts`, with no provider wrapper at all.
MUST mount `<Toasts />` yourself somewhere in the app; nothing — not the `toast()` call, not the `plugin.js` installer — mounts it for you, and a call before it is mounted raises nothing and shows nothing.
MUST expect `toast(options)` to push a reactive row onto a module-level `toasts` ref and to return a random id of the form `toast-<6 chars>`; it never throws and never checks whether a renderer exists.
MUST expect `options.position` to default to `top-center`, and MUST expect `Toasts` to render one `TransitionGroup` per one of six positions, placing a given row under whichever position it was given.
MUST pass `timeout` in seconds; `Toast.vue`'s `mounted` hook multiplies it by 1000 and only schedules the auto-close `setTimeout` when `timeout > 0`, with a default of `5`.
NEVER pass `timeout: 0` expecting the default five seconds: zero and any other non-positive value skip the `setTimeout` entirely, so the toast stays until the reader closes it by hand.
MUST expect `text` to be rendered with `v-html`, unsanitised; MUST NOT pass it unescaped user input.
MUST expect no `success`, `error`, `warning` or `info` helper and no tag allow-list at this version; `icon` and `iconClasses` are plain props the caller sets itself.

## how

The call and the render are separate, and the installed version adds no provider to bridge them: `toast()` only ever writes to a module-level ref, and the `Toasts` component you must place in the app tree is the only thing that reads it. A `toast()` call that produces no visible toast means `<Toasts />` is not mounted on the current page, not that the call failed — it never fails.

Timeout is the other sharp edge. It is seconds in, multiplied by 1000 for the `setTimeout`, and the multiplication only happens when the value is greater than zero, so a `0` meant to mean "default" instead means "never auto-closes."
