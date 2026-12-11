---
name: boot-check-as-role-user
description: A login page 200 and a 200 asset do not prove the desk opens, because get_bootinfo runs per user on the request path and a hook that raises breaks every desk load for that user.
triggers: ["get_bootinfo", "boot_session", "SessionBootFailed", "desk does not open after update", "login 200 but desk is down", "boot hook crashed", "deploy check passes but users cannot open the desk", "bootinfo workspace_sidebar_item", "desktop_icons", "check desk after deploy as a role user"]
product: frappe
unverified: "frappe/boot.py:get_sidebar_items absent from boot.py; sidebar logic now in desk/doctype/sidebar/sidebar.py"
---

# Boot check as a role user

## paths

frappe/boot.py — get_bootinfo
frappe/sessions.py — get, Session.update, update_user_metadata
frappe/app.py — after_response hook that schedules Session.update; handle_exception
frappe/sessions.py — get_expiry_in_seconds, get_expiry_period, Session.get_session_data_from_cache
frappe/utils/error.py — log_error_snapshot
werkzeug/test.py — Client.__init__, Client._add_cookies_to_wsgi, Client.run_wsgi_app
frappe/desk/doctype/desktop_icon/desktop_icon.py — get_desktop_icons

## rules

MUST run `get_bootinfo` once per site as Administrator and as at least two non-admin role users before reporting a deploy check as PASS.
MUST run it as `frappe.set_user(<user>)` followed by `frappe.boot.get_bootinfo()` and MUST read any exception as FAIL.
MUST also GET `/desk` over HTTP with a real session cookie for each of those users, because a script boot is not the request path and a second crash was missed by the script alone.
MUST report `User.last_active` and `User.last_ip` as expected writes for each user the desk check GETs `/desk` for, because `Session.update` runs after the response through `update_user_metadata` and commits; the user's next real request overwrites both fields, and `last_login` and the login Activity Log stay unchanged when the session is created without `LoginManager`.
MUST read `web.error.log` for `SessionBootFailed` after the restart.
NEVER read a `/login` 200 or an asset 200 as proof that the desk opens.
MUST re-verify every app boot hook against the new framework after an update, because `get_bootinfo` builds keys such as `workspace_sidebar_item` and `desktop_icons` that the framework itself may rename or drop between releases.
MUST give a hand-built test session a `session_expiry` of three colon parts, `HH:MM:SS` such as `00:10:00`, because `get_expiry_in_seconds` reads `parts[2]` and a two-part value such as `00:10` raises `IndexError` on every request that reads the session from cache.
MUST NOT read the padding in `get_expiry_period` as covering session data, because it pads only the System Settings value and `Session.get_session_data_from_cache` passes the stored `session_expiry` to `get_expiry_in_seconds` unpadded.
MUST expect each such failing request to write one Error Log row, because `handle_exception` calls `log_error_snapshot` for any status of 500 or above and that calls `log_error` (deferred insert); a deploy check that built two-part sessions MUST list and report those rows as its own writes.
MUST build the werkzeug test `Client` with `use_cookies=False` when it sends a hand-set `Cookie` header, because with `use_cookies=True` `_add_cookies_to_wsgi` overwrites `HTTP_COOKIE` with the jar value, or removes it when the jar is empty, so the hand-set header never reaches the app and the request runs as Guest.
MUST pass the session cookie through the jar (`set_cookie`) when the client keeps `use_cookies=True`, because the jar is then the only source of the `Cookie` header.

## how

`get_bootinfo` builds one dict per user at desk load, and a hook an app adds to `boot_session` runs inside it. An exception there fails the desk for every user whose boot reaches the hook, while the login page and static assets keep answering 200. Role users matter because the sidebar and desktop-icon builders filter by the user's permissions.

Read at frappe 16.61.0 and werkzeug 3.1.9.

Unverified here: the claim that frappe 16.50 dropped `bootinfo.workspace_sidebar_item`. The installed tree is 16.33.0 and still sets it in `get_bootinfo`; read the 16.50 tree on the server before citing it.
