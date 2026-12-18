---
name: dialog-imperative
description: dialog.confirm, dialog.prompt and dialog.danger return a handle synchronously, not a promise; the work goes in onConfirm, whose throw shows an inline error and keeps the dialog open, and nothing appears unless Dialogs is mounted.
triggers: ["dialog.confirm", "dialog.prompt", "dialog.danger", "imperative dialog frappe-ui", "ConfirmDialog replacement", "await dialog.confirm returns immediately", "confirm dialog does not show", "prompt dialog values", "onConfirm setError", "required field blocks prompt submit without message", "DialogHandle close", "Dialogs component not mounted"]
product: frappe-ui
verified_version: "1.1.0"
---

# Imperative dialog

## paths

src/utils/dialog.ts — dialog, confirm, prompt, danger, DialogControl, PromptControl, DialogHandle, ConfirmArgs, PromptArgs, PromptField, dialogs, stack
src/components/Dialogs.vue — dialogs
src/components/FrappeUIProvider/FrappeUIProvider.vue — Dialogs, ToastProvider

## rules

MUST expect `dialog.confirm`, `dialog.prompt` and `dialog.danger` to return a `DialogHandle` carrying only `close`, synchronously, so `await` on the call resolves at once and never waits for the user.
MUST put the confirmed work inside `onConfirm`, which receives `close` and `setError`, and `values` as well for a prompt.
MUST expect the dialog to hold a loading state while `onConfirm` runs, to close itself when it resolves, and to show the thrown message inline and stay open when it throws.
MUST expect a confirm with no `onConfirm` to close on the confirm click and do nothing else.
MUST pass `onConfirm` to `dialog.prompt`; its type requires one.
MUST expect a prompt to block submit with no message while a `required` field is empty, then to run every field `validate` in parallel and to call `onConfirm` only when all pass.
MUST mount `<Dialogs />` once in the app, or wrap the app in `FrappeUIProvider`, which mounts it with `ToastProvider`; a call with no renderer mounted shows nothing.
MUST expect `dialog.danger` to be `confirm` with the danger presentation.
MUST expect the dialog stack to be one module singleton, so two copies of the package in one page still render through one `<Dialogs />`.
NEVER import `ConfirmDialog`; the package carries no component of that name.

## values

namespace: `dialog` with `confirm`, `prompt`, `danger`
returns: `DialogHandle` `{ close }`, synchronous
onConfirm context: `{ close, setError }`, plus `values` for prompt
onConfirm throw: inline error, loading reset, dialog stays open
onConfirm resolve: dialog closes
prompt field types: text, textarea, select, checkbox, combobox
renderer: `<Dialogs />`, mounted by `FrappeUIProvider`

## how

The call opens a dialog and hands back a way to close it; it does not ask a question and wait for the answer. Code written as `if (await dialog.confirm(...))` runs its branch immediately with a handle object, which is truthy, so the destructive action fires before the user has seen the dialog.

Move the action into `onConfirm` and let a throw be the failure path; the dialog already knows how to show it and let the user retry.
