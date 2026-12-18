---
name: doc-store
description: One ref per doctype and name is shared by every useDoc in the page, a write whose request was dispatched before the last admitted write is dropped whole, and a stale entry keeps its in-memory value while only its IndexedDB copy is evicted.
triggers: ["frappe-ui doc store shared ref", "getDoc cache eviction", "docStore stale", "docStore write gate", "older response overwrote newer save", "setDoc stamp LOCAL_WRITE", "the form i was editing suddenly reset to the saved values", "two screens on the same record keep overwriting each other", "why did my unsaved edits disappear when something refreshed", "how do i stop one component's refresh from changing another", "record data is shared between components and i want it separate", "a slow response came back and replaced my newer save", "the deleted record came back after a late response", "opening the record again after a while throws an error", "coming back to the same record a few minutes later breaks the page"]
product: frappe-ui
verified_version: "1.1.0"
---

# docStore

## paths

src/data-fetching/docStore.ts — DocStore, docStore, publish, getDoc, setDoc, setDocs, loadDoc, readFromCache, invalidateDoc, removeDoc, cleanup, isStale, clearAll, setCacheTimeout
src/data-fetching/writeGate.ts — writeGate, admit, seal, LOCAL_WRITE, docKey
src/data-fetching/useDoc/useDoc.ts — useDoc
src/data-fetching/idbStore.ts — idbStore

## rules

MUST expect `docStore` to be one exported instance shared by every component in the page.
MUST expect `getDoc` to create a `ref(null)` for a key only on first sight and to return that same ref on every later call, so two `useDoc` calls on one record read one ref.
MUST expect `publish` to assign the whole document onto that ref rather than merge into it, so a save or a background refetch started anywhere replaces what every other mounted `useDoc` on that record renders.
MUST expect `setDoc` to require a stamp and to drop the write whole — no publish, no IndexedDB write — when `writeGate.admit` finds a later-dispatched write already applied to that key.
MUST pass `LOCAL_WRITE` only for a document no request produced, because that stamp is always admitted and records nothing.
MUST expect `removeDoc` to seal the key, so every write still in flight for that record is refused after a delete succeeds, and `invalidateDoc` to clear the entry without sealing it.
MUST expect a stale `getDoc` to return the same ref with its in-memory value, and the reload it starts to drop the timestamp, delete the IndexedDB copy unless `staleOnError` is set, and re-read IndexedDB without asking the server.
MUST refetch through `useDoc`'s `reload` where a record must be fresh, because staleness never sends a request.
MUST expect a cached read that finishes after a newer publish, or after the entry was cleared, to be skipped by the revision check.
MUST expect the IndexedDB key to carry the signed-in user, and MUST pass at least one minute to `setCacheTimeout`.
MUST expect frappe-ui 0.1.105, which hrms/frontend and hrms/roster ship, to delete the map entry inside the stale reload, so `getDoc` there can hand back `undefined` for a record revisited past the timeout.

## values

map: `docs`, key `<doctype>/<name>`, value `Ref<Doc | null>`
clock: `lastFetched`, one timestamp per key, set before the ref is assigned
order: `revisions`, one counter per key, bumped on every publish and every cleanup
gate: `writeGate.admit(key, stamp)` refuses a sequence below the last applied one
cacheTimeout: 5 minutes, `setCacheTimeout` in minutes, under 1 throws
persistence: `idbStore`, key `doc:<cache version>:<doctype>/<name>` under the signed-in user
stale reload: drops the timestamp, deletes the IndexedDB copy unless `staleOnError`, re-reads IndexedDB
removeDoc: seals the key, then clears it
invalidateDoc: clears the key, no seal

## how

The store trades isolation for consistency and does not say so. Two screens on one record stay in step for free, and neither can opt out — a background refetch on one replaces the other's document mid-edit. Ask, before binding a form to `useDoc`, whether anything else in the page holds the same record.

Order is decided by when a request was sent, not when it came back. A save sent after a read wins even if the read answers last, and a delete beats every response still on the wire. That is why a write site has to say which request produced the document: a write with no stamp cannot be placed and does not compile.

Staleness here means "the browser copy may be old", not "fetch again". The page keeps showing the last value it had, and only a reload through the composable brings the server's version.
