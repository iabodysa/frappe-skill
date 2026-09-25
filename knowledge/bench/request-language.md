---
name: request-language
description: get_language sets frappe.local.lang once per request in a fixed priority, and a logged-in user's cookie and Accept-Language header are never consulted at all.
triggers: ["get_language", "guest language", "preferred_language cookie", "get_preferred_language_cookie", "form_dict _lang priority"]
product: frappe
---

# Request language

## paths

frappe/translate.py — get_language, get_preferred_language_cookie

## rules

MUST expect get_language to resolve frappe.local.lang in this order: form_dict._lang, then — for a Guest only — the preferred_language cookie, then — for a Guest only — the Accept-Language header, then the User document's language, then System Settings' language, falling back to "en".
MUST expect a logged-in user (session.user != Guest) to return frappe.local.lang right after the form_dict._lang check; the cookie and the header are never read for them at all.
MUST read get_preferred_language_cookie as a plain frappe.request.cookies.get("preferred_language") with no further validation.

## values

priority: form_dict._lang > cookie preferred_language (Guest only) > Accept-Language header (Guest only) > User.language (logged-in only) > System Settings.language > "en"
cookie name: preferred_language
