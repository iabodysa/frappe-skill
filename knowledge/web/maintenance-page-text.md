---
name: maintenance-page-text
description: The maintenance page text is two translated strings in handle_session_stopped, and a site stays 503 for up to sixty seconds after maintenance mode is switched off because site_config is cached per worker.
triggers: ["maintenance page text", "handle_session_stopped", "SessionStopped", "The system is being updated", "set-maintenance-mode", "custom maintenance message", "site still 503 after maintenance off", "allow_reads_during_maintenance", "change the updating message"]
product: frappe
---

# Maintenance page text

## paths

frappe/utils/response.py — handle_session_stopped
frappe/app.py — application, handle_exception
frappe/config.py — _cached_get_site_config
frappe/utils/caching.py — site_cache

## rules

MUST expect a request to raise `SessionStopped` when `conf.maintenance_mode` is set and `allow_reads_during_maintenance` is not, and MUST expect `handle_exception` to answer it through `handle_session_stopped` with status 503.
MUST expect the title `Updating` and the message `The system is being updated. Please refresh again after a few moments.` to be the only text, passed through `_()`; adding a translation row for those two source strings changes the text without touching framework source.
MUST read an in-place edit of `response.py` as lost on the next `bench update` or version upgrade.
MUST expect the site to keep answering 503 for up to sixty seconds after maintenance mode is turned off, because `site_cache(ttl=60)` holds the site config per worker process and is not shared between workers.
MUST back up `response.py` with `cp -p` before any edit, run `python3 -c "import ast,sys;ast.parse(open(sys.argv[1]).read())" <file>` after it, and restart the web workers so they load the new text.
NEVER treat the edit as owner-free on a live server; each remote write needs the owner's approval for that command.

## how

The text lives in one function and nothing reads it from settings. The two supported routes are a translation row for the two English strings, or a patched `response.py` that workers load only at start. The patched route needs a restart of the web workers to appear and a restore of the original file afterwards, which needs no restart because the text only shows while maintenance mode is on.
