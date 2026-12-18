---
name: use-doctype
description: each write submit gets its own request and isLoading answers per target, but data and error belong to the newest submit, so a handler that reads them after an older row's submit reads another row's answer.
triggers: ["useDocType runMethod loading state", "second submit before first resolves", "the spinner shows on the wrong row when i click two buttons quickly", "why does the first row stop showing loading when i click a second one", "clicking approve on several rows at once and only the last one spins", "the loading indicator jumps to another row on its own", "i click delete on two records and one of them never shows it is working", "does firing the same action on many rows at the same time break the loading state", "the button stays stuck as if nothing happened after a rapid second click", "the error from my check does not appear anywhere in the form", "why do i get the wrong error message back when a check fails", "the deleted record is gone from the server but still sitting in my list", "how do i run the same action on a whole table of rows safely"]
product: frappe-ui
verified_version: "1.1.0"
---

# useDoctype

## paths

src/data-fetching/useDoctype/useDoctype.ts — useDoctype, useInsert, useDelete, useSetValue, useRunDocMethod, useRunMethod, isLoading
src/data-fetching/useAction.ts — useAction, submit, isLoading, startPending, finishPending
src/data-fetching/docStore.ts — docStore, removeDoc
src/data-fetching/useList/listStore.ts — listStore, removeRow

## rules

MUST expect `insert`, `delete`, `setValue`, `runDocMethod` and `runMethod` each to be one `useAction`, which builds a separate call per submit, so concurrent submits neither abort each other nor share a response.
MUST expect `isLoading` to answer per target — the document name for `delete`, `name/method` for `runDocMethod`, the method for `runMethod` — and `loading` to be true while any submit of that action is in flight.
MUST expect `data` and `error` to be written only by the newest submit, so a late answer from an older submit writes neither.
MUST read the result of one row's submit from the value its own `submit` promise resolves to, never from the shared `data`.
MUST expect `data` to keep the last successful response after a failure, and MUST read `error` to tell a failed submit from a successful one.
MUST expect `submit` to reject on a failed request and on a `validate` that returns a message, and to send nothing in the second case.
MUST expect `onSuccess` and `onError` to be skipped for a submit when a newer submit on the same target already succeeded, while every store write still goes through the dispatch-ordered gate.
MUST expect the delete success to remove the document from `docStore` with a seal and the row from every `useList` on the doctype.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to keep one url ref per instance there, so a second submit moves the loading state and the response onto the newer call.

## values

insert url: `/api/v2/document/<doctype>`, POST, no target
delete url: `/api/v2/document/<doctype>/<name>`, DELETE, target name
runDocMethod url: `/api/v2/document/<doctype>/<name>/method/<method>`, POST, target `name/method`
runMethod url: `/api/v2/method/<doctype>/<method>`, POST, target method
per submit: own call, own promise, own outcome
shared per action: `loading`, `data`, `error`
data and error writer: the newest submit only
validate: a returned message rejects before the request

## how

Each action is several calls behind one interface. The spinner now lands on the right row because loading is counted per target, but `data` and `error` are still one pair of refs for the whole action, held by whichever submit started last. A list that fires one action per row and then reads `data` reads the last row's answer for every row.

Take each row's outcome from its own promise. The shared refs are for a single-submit form, where newest and only are the same submit.
