---
name: use-doc
description: useDoc takes no cacheKey, refetch, params or onSuccess option and returns doc rather than data; onSuccess is a method that registers a callback, and a methods key that names a built-in member throws at setup.
triggers: ["useDoc options", "useDoc cacheKey", "useDoc onSuccess", "useDoc returns doc not data", "useDoc methods", "useDoc name ref", "useDoc reactive name", "useDoc immediate", "my onSuccess option on useDoc never runs", "useDoc data is undefined", "passing cacheKey to useDoc does nothing", "the record does not reload when the route changes", "useDoc throws a method name error", "how do i run a whitelisted document method with useDoc", "useDoc setValue delete"]
product: frappe-ui
verified_version: "1.1.0"
---

# useDoc

## paths

src/data-fetching/useDoc/useDoc.ts — useDoc, UseDocOptions, DocMethodOption, RESERVED_DOC_MEMBERS
src/data-fetching/docStore.ts — docStore, getDoc, setDoc, removeDoc, invalidateDoc
src/data-fetching/useIsolatedCall.ts — useIsolatedCall

## rules

MUST pass only `doctype`, `name`, `baseUrl`, `url`, `methods`, `immediate`, `staleOnError` and `transform`; every other key is dropped at runtime, and only a typed call site reports it.
MUST read the record from `doc`, a computed over the shared `docStore` ref, and NEVER from a `data` member, which the returned object does not carry.
MUST register a success handler by calling `onSuccess(callback)` on the returned object, and MUST call the function it returns to remove the handler, because the option of that name is not read.
MUST expect `name` to accept a ref or a getter, the url to be a computed over it, and the fetch to run with `refetch` on, so a change of `name` fetches the new record.
MUST expect `immediate` to fire only while `name` is a non-empty string after trimming, and `doc` to be `null` for an empty name.
MUST expect a fetch success to write the document into `docStore` before `transform` runs, so the store keeps the server's shape and `transform` runs again on every read of `doc`.
MUST expect a `transform` that throws on read to invalidate the store entry and return `null` for `doc`.
MUST expect a `methods` entry to build a POST to the document method endpoint with `immediate` and `refetch` forced off, each entry its own isolated call.
MUST expect a `methods` key that names a returned member — `doc`, `error`, `loading`, `setValue`, `delete`, `reload`, `onSuccess` and the rest — to throw at setup.
MUST expect `setValue` to PUT to the document endpoint and `delete` to send DELETE there, each writing `docStore` and `listStore` through the dispatch-ordered gate.
MUST expect the fetch success to patch the matching row in every `useList` on that doctype.

## values

options: doctype, name, baseUrl, url, methods, immediate, staleOnError, transform
absent options: cacheKey, refetch, params, onSuccess, onError
defaults: immediate true, staleOnError false
get url: `/api/v2/document/<doctype>/<name>`, or `baseUrl` plus `url` when `url` is given
returned: doc, error, loading, aborted, canAbort, isFetching, isFinished, execute, fetch, reload, abort, setValue, delete, onSuccess, then each method
method url: `/api/v2/document/<doctype>/<name>/method/<method>`
setValue: PUT, isolated call
delete: DELETE, isolated call, removes the store entry and the list row

## how

`useDoc` looks like `useCall` with a doctype and is not one. It owns no cache key because the document lives in the shared store, and it owns no `data` because the store ref is the data. Options copied from a `useCall` call site are dropped in silence, so a handler passed as `onSuccess: fn` never fires and the screen looks like the request never finished.

Follow a route by handing `name` a getter, not by building a new composable per record; the url follows the getter and the store hands back the ref for the new key.
