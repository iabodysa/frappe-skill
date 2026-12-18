---
name: use-call
description: The params passed to submit are stored in submitParams and sent by every later call until reset; submit rejects on failure while execute, fetch and reload resolve, and a throw in beforeSubmit cancels the request.
triggers: ["useCall submit params stay after first submit", "useCall error handling", "useCall options", "useCall refetch default", "useCall cacheKey reactive", "useCall immediate false submit", "the filters stopped updating after i clicked the button once", "it keeps sending the same old values on every later request", "why is my request using yesterday's filter instead of the new one", "my validation check throws but the request goes out anyway", "how do i actually block a request before it is sent", "my catch block never runs after reload fails", "submit throws but execute does not", "changing the cache key does nothing", "two users on one browser see each other's cached data", "old data shows up before the new response arrives", "how do i go back to the reactive parameters after passing them by hand once"]
product: frappe-ui
verified_version: "1.1.0"
---

# useCall

## paths

src/data-fetching/useCall/useCall.ts — useCall, computedParams, submit, reset, execute, whenSettled, canUseCachedFallback, transformCached
src/data-fetching/useCall/types.ts — UseCallOptions, CacheKey
src/data-fetching/utils.ts — normalizeCacheKey, withCacheNamespace
src/data-fetching/idbStore.ts — idbStore

## rules

MUST expect `computedParams` to read `submitParams` first and to fall back to the `params` option, function or value, only while `submitParams` is falsy.
MUST expect `submit(params)` to write `submitParams` whenever the argument is not null, and MUST expect nothing but `reset()` to clear it.
MUST call `reset()` to hand control back to a reactive `params` option after any `submit` that carried an argument, because every later execute keeps sending the stored values.
MUST expect `submit` to await `beforeSubmit` before it writes `submitParams`, so a throw or a rejected promise there sends nothing and rejects `submit`.
MUST expect `submit` to reject with `error`, the stored fetch error, when its own request fails, and MUST wrap every `submit` in `try`/`catch` or `.catch`.
MUST expect `execute`, `fetch` and `reload` to be one function that resolves to `data` or `null` on a failure, and MUST read `error` after it, because no `catch` around it ever fires for a server failure.
MUST expect `refetch` to default to false and `immediate` to default to true, so the composable fires once at setup and then only on `execute` or `submit`.
MUST pass `immediate: false` and `await submit(...)` for a write, because the default fires the call at setup with the setup params.
MUST expect `submit` under `refetch: true` to wait for the request the params watcher sent, and to send one itself only when no request carried the new params.
MUST expect `cacheKey` to be turned into the storage key once at setup, so a later change to the value it was built from never moves the cache.
MUST expect that storage key to carry the signed-in user read from the `user_id` cookie, so two users on one browser never read each other's cached response, and a guest key is shared.
MUST expect a cached response to be served through `data` while the call is loading, unfinished, empty or failed, and on a failure only when `staleOnError` is true and the error is not a server answer.
MUST expect the cache to hold the response as the server sent it and `transform` to run again on every read of it.
MUST expect an `onSuccess`, `onError` or `onStoreWrite` that throws to be caught and logged, and to change nothing the caller reads.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to call `beforeSubmit` without awaiting it and to return nothing from `submit` while `refetch` is true, so a rejected promise from `beforeSubmit` sends the request there.

## values

options: url, method, params, cacheKey, staleOnError, immediate, refetch, baseUrl, initialData, beforeSubmit, transform, onSuccess, onError
defaults: method GET, immediate true, refetch false, staleOnError false
params order: `submitParams`, then a `params` function, then a `params` value, then an empty object
clears `submitParams`: `reset()` only
beforeSubmit throw: request not sent, `submit` rejects
submit failure: rejects with `error`
execute, fetch, reload: one function, resolves to `data` or `null`
cacheKey: built once at setup, prefixed `useCall:<cache version>`, namespaced by the `user_id` cookie
GET url: base plus the params as a query string

## how

`submit` looks like a one-shot call and changes the composable for the rest of its life. Passing params once makes `submitParams` the source of every later request instead of the reactive `params` option, so a filter that stopped updating after the user pressed a button is this, not a broken watcher. Either always pass params to `submit`, or never — mixing the two is what produces the stale request.

The two calling styles answer failure differently on purpose. `submit` is the write path and rejects, so a success branch after an `await` never runs on a failure. `execute` is the read path and resolves, so its caller has to look at `error`. Code that awaits `reload()` inside a `try` and expects the `catch` to fire is reading the write contract onto the read path.

The cache key is a value taken once, not a binding. A key built from a ref or a route parameter keeps the key it had at setup, so a screen that changes its record and expects a fresh cache entry has to build a new composable.
