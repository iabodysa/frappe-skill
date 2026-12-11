---
name: unversioned-asset-url
description: bundled_asset swaps in a hashed build path only for a path that contains `.bundle.`, so a plain stylesheet or script named in a hook keeps one URL across releases and a browser keeps serving the old body from its cache.
triggers: ["bundled_asset", "include_style", "include_script", "abs_url", "web_include_css", "web_include_js", "app_include_css", "css not updating after deploy", "old css still served after deploy", "login page shows the old style", "stylesheet cached after update", "users see the old design until they clear site data", "hard refresh still shows the old css", "asset url has no version", "cache busting for a css file", "stale cached css"]
product: frappe
---

# Asset URL without a version

## paths

frappe/utils/jinja_globals.py — bundled_asset, include_style, include_script
frappe/website/utils.py — abs_url

## rules

MUST expect `bundled_asset` to look a path up in the build manifest only when the path contains `.bundle.` and does not start with `/assets`; every other path goes through `abs_url` and comes back as written, with no hash and no version query.
MUST expect `include_style` and `include_script` to emit that unchanged URL, so a file edited in place keeps the address a browser already holds a cached body for.
MUST ship a stylesheet or script that changes between releases as a `.bundle.` entry, whose built file name carries a content hash, or MUST write a version query into the hook path and change it on every release; `abs_url` keeps a query string.
NEVER read the deployed file on disk, or a request made without a cache, as proof of what a returning browser renders; the test is a browser that visited before the deploy.
MUST read the cache lifetime of `/assets` from the web server config and not from this function; the bench leaf `setup` carries it.

## values

hashed: a path containing `.bundle.` that does not start with `/assets`
RTL twin: `rtl_` prefixed before the manifest lookup, for a `.css` bundle in a right-to-left language
unchanged: every other path, a leading `/` added where it is missing
manifest miss: the path as written

## how

The framework versions an asset by renaming the file, not by tagging the URL. The build writes a
hashed name into the manifest and `bundled_asset` substitutes it, which makes every release a new
address. A path outside that scheme has no such step, so its address is permanent and the only thing
deciding whether a browser asks again is the cache header the web server sent last time.

Ask of a style that looks old after a deploy: is the URL in the page source the same string it was
before the deploy? If it is, the browser has no reason to refetch, and the remedy is a new address,
never a second deploy of the same file.
