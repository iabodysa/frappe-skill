---
name: signup
description: A guest creates their own, already-enabled User record through the whitelisted, guest-callable sign_up call, gated by disable_signup, and finishes by setting a password from the same reset-password link the welcome email carries; complete_signup.py ships as an empty stub at this version.
triggers: ["sign_up", "disable_signup", "signup", "sign up", "just in time signup", "complete_signup.py is empty"]
product: frappe
verified_version: "16.33.0"
---

# Signup

## paths

frappe/core/doctype/user/user.py — sign_up, send_welcome_mail_to_user, _reset_password
frappe/www/login.py — context["disable_signup"]
frappe/templates/signup.html — signup_fullname, signup_email

## rules

MUST read sign_up as a guest-callable whitelisted method on User, not a www controller; the login page's signup form posts to it directly.
MUST gate signup with disable_signup, read inside sign_up itself — hiding the form on the login page is cosmetic, the check inside the whitelisted call is the one that cannot be bypassed.
MUST expect the User sign_up creates to be inserted with `enabled: 1` and a random password; it is usable immediately and is not held back in a disabled or unverified state.
MUST expect the welcome email's link to come from `_reset_password`, the same link a password reset sends; there is no separate signup-completion endpoint at this version, and `frappe/www/complete_signup.py` carries no code — only a licence header.
NEVER treat OAuth or social login as the signup mechanism; those authenticate against an existing or already-linked identity and never call sign_up. There is no separate "just in time" provisioning path in core.

## values

entry point: frappe.core.doctype.user.user.sign_up (allow_guest)
gate: disable_signup
finisher: User._reset_password, reused from the password-reset flow
