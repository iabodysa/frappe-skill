---
name: toast
description: frappe-ui 1.1.0 toast() publishes to vue-sonner, whose Toaster only sees toasts published after it subscribes, so a toast fired before ToastProvider mounts is dropped silently; string messages are sanitised down to six inline tags.
triggers: ["toast", "toast.success", "toast.error", "toast.warning", "toast.info", "toast.message", "toast.promise", "toast.create", "ToastProvider", "FrappeUIProvider", "Toaster", "vue-sonner", "Toasts", "DOMPurify", "ALLOWED_TAGS", "duration", "frappe-ui toast", "nothing pops up when i show a message", "my message never appears anywhere on the screen", "the toast from onMounted never shows", "toast works on click but not on page load", "how do i show a toast in frappe-ui", "toast.create is not a function", "my html in the toast is stripped", "the toast closes too fast", "the toast never auto closes"]
product: frappe-ui
verified_version: "1.1.0"
---

# Toast

## paths

src/components/Toast/toast.ts — toast, toastFn, dispatch, renderSafeHTML, withSafeDescription, ALLOWED_TAGS
src/components/Toast/ToastProvider.vue — Toaster
src/components/FrappeUIProvider/FrappeUIProvider.vue — ToastProvider, Dialogs
src/index.ts — toast, ToastProvider, FrappeUIProvider

## rules

MUST call `toast(message, options)` or one of `toast.success`, `toast.error`, `toast.warning`, `toast.info`, `toast.message`, `toast.loading`, `toast.custom` and `toast.promise`; the export is vue-sonner's `toast` with those creators wrapped.
MUST replace a `toast.create` call with `toast()` or `toast.message`; the wrapper adds no `create`.
MUST mount `<ToastProvider />` or `<FrappeUIProvider>` once; `toast()` raises nothing and shows nothing without it.
MUST place the provider BEFORE the app content, because vue-sonner's `Toaster` only receives toasts published after it subscribes, and a toast fired from an earlier `setup()` or `onMounted()` is dropped with no error.
MUST expect `FrappeUIProvider` to render `ToastProvider` ahead of its slot and `Dialogs` after it, which is why a page-load toast lands under it.
MUST expect a string message and a string `description` to pass through DOMPurify with only `a`, `em`, `strong`, `i`, `b` and `u` allowed; every other tag is stripped.
MUST expect the state strings of `toast.promise` to skip that sanitising; only its `description` is covered.
MUST pass a lifetime as vue-sonner's `duration` in milliseconds; `ToastProvider` sets none, so vue-sonner 2.0.9's default of 4000 applies.
MUST expect the provider to stack toasts bottom-right with a close button and at most three visible.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to export `toast(options)` and a `Toasts` renderer instead, with `timeout` in seconds, `text` rendered unsanitised through `v-html`, and `timeout: 0` meaning never close.

## values

creators: toast, success, error, warning, info, message, loading, custom, promise
sanitised tags kept: a, em, strong, i, b, u
provider: position bottom-right, closeButton true, expand false, richColors false, visibleToasts 3, unstyled
default lifetime: 4000 ms, from vue-sonner 2.0.9 in erpnext/islands

## how

The call and the render are two halves joined by vue-sonner's toast state, and that state does not replay. The `Toaster` inside `ToastProvider` subscribes when it mounts and sees only what is published afterwards. A toast that works on a button click but never on page load is a provider mounted after the component that fired it; moving the provider ahead of the content, as `FrappeUIProvider` does, is the fix.

HTML in a message is no longer trusted. A string is sanitised to six inline tags, so a link survives and a list, a line break tag or a styled span does not.
