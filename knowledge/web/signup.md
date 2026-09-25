---
name: signup
description: A guest creates their own User record through the whitelisted, guest-callable sign_up call, gated by Website Settings' disable_signup, and the account stays unverified until complete_signup runs from the emailed link.
triggers: ["sign_up", "disable_signup", "complete_signup", "signup", "sign up", "just in time signup"]
product: frappe
---

# Signup

## paths

frappe/core/doctype/user/user.py — sign_up
frappe/www/login.py — context["disable_signup"]
frappe/www/complete_signup.py — finishes the account sign_up starts
frappe/templates/signup.html — the guest-facing form

## rules

MUST read sign_up as a guest-callable whitelisted method on User, not a www controller; the login page's signup form posts to it directly.
MUST gate signup with Website Settings' disable_signup, read inside sign_up itself — hiding the form on the login page is cosmetic, the check inside the whitelisted call is the one that cannot be bypassed.
MUST expect the User sign_up creates to stay disabled and unverified until complete_signup runs from the link the welcome email carries.
NEVER treat OAuth or social login as the signup mechanism; those authenticate against an existing or already-linked identity and never call sign_up. There is no separate "just in time" provisioning path in core.

## values

entry point: frappe.core.doctype.user.user.sign_up (allow_guest)
gate: Website Settings.disable_signup
finisher: frappe/www/complete_signup.py
