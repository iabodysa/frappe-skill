---
name: use-new-doc
description: doc holds only what was typed — submit resolves to the caller's own created document and writes nothing back, and each submit is its own request, so a second submit creates a second record.
triggers: ["useNewDoc submit creates duplicate", "new doc form state", "useNewDoc options", "useNewDoc cacheKey refetch", "clicking save twice creates two identical records", "why did submitting the form a second time make a duplicate", "the form still shows what i typed after it saved instead of the real record", "the id of the new record is empty right after creating it", "fields the server fills in are blank on my screen after saving", "the default values set by the backend never show up in the form", "how do i clear the form after it saves", "the generated number is missing until i reload the page", "user double clicks the create button and we get two entries", "why is the saved record different from what my form shows", "how do i get the record that was actually created back from the save"]
product: frappe-ui
verified_version: "1.1.0"
---

# useNewDoc

## paths

src/data-fetching/useNewDoc/useNewDoc.ts — useNewDoc, UseNewDocOptions, submit
src/data-fetching/useIsolatedCall.ts — useIsolatedCall
src/data-fetching/docStore.ts — docStore, setDoc

## rules

MUST expect `doc` to be the reactive object built from the initial values once, and MUST expect the params function to re-read its fields on every submit.
MUST expect `submit` to resolve to the document the server answered for this call, with `doctype` merged in, and never to the store's copy, which another request for the same name may have won.
MUST expect `submit` to assign nothing onto `doc`, so an autoname, a field default and a controller-set value appear only in the resolved document while a form bound to `doc` still shows what was typed.
MUST expect each `submit` to send its own request, so two clicks send two inserts and neither aborts the other.
MUST expect `doc` to keep its fields after a successful submit, so a second call posts the same values as a new create and produces a second record.
MUST discard the instance, or block re-entry, once submit resolves.
MUST expect `submit` to reject on a failed request and also on a response that carries no `name`.
MUST expect `url`, `method`, `params`, `immediate`, `refetch`, `cacheKey` and `staleOnError` to be refused by the options type and `immediate` and `refetch` to be forced false after the caller's options are spread.
MUST expect the created document to reach `docStore` through the dispatch-ordered gate before `submit` resolves.

## values

doc: `reactive(initialValues)`, never written back, never cleared
params: read from `doc` on each submit, each value unwrapped
submit resolves to: this call's own response plus `doctype`
submit rejects: request failure, or a response with no `name`
request: one isolated POST per submit to `/api/v2/document/<doctype>`
refused options: url, method, params, immediate, refetch, cacheKey, staleOnError
forced: immediate false, refetch false

## how

The composable owns the draft and the store owns the record, and the two never meet. That is workable as long as the code treats the resolved value as the record and the reactive object as the values that were typed, which are now spent. The failure is a form that stays on screen after creating: it is still bound to `doc`, still editable, and its button still creates.

Route away, or replace the instance, on the resolution — not on the click.
