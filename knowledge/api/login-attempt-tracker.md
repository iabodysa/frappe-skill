---
name: login-attempt-tracker
description: LoginAttemptTracker is a Redis-hash failed-attempt counter keyed by an arbitrary string, not restricted to login or username use, and the login form's lockout count and lock seconds come from two System Settings fields where a count of 0 means no lock.
triggers: ["LoginAttemptTracker", "lock the account after failed attempts", "N wrong attempts locks for M minutes", "OTP attempt lockout", "PIN attempt lockout", "reuse the login lockout counter for something else", "a general purpose failed attempt counter", "max_consecutive_login_attempts", "lock_interval"]
product: frappe
---

# Login attempt tracker

## paths

frappe/auth.py — LoginAttemptTracker, get_login_attempt_tracker
frappe/core/doctype/system_settings/system_settings.json — allow_consecutive_login_attempts, allow_login_after_fail

## rules

MUST construct `LoginAttemptTracker(key, max_consecutive_login_attempts, lock_interval)` with any string as `key`; the class stores it as `self.key` and is not restricted to a username.
NEVER read `user_name` as the supported parameter; it is kept only as a deprecated alias for `key` and emits a deprecation warning.
MUST reuse this class for any "N consecutive wrong attempts locks the key for M minutes" requirement — an OTP id, a PIN attempt, a per-device counter — instead of writing a new Redis counter.
MUST set the lockout for the login form in System Settings: `allow_consecutive_login_attempts` is the failure count and `allow_login_after_fail` is the lock in seconds; `get_login_attempt_tracker` passes both to the tracker.
MUST expect `allow_consecutive_login_attempts` at 0 to switch the lock off: the tracker is still built, with the class defaults, and the locked check is skipped, so wrong passwords are never refused.
MUST keep `allow_consecutive_login_attempts` at 5 and `allow_login_after_fail` at 600 on a site reachable from the internet. — policy, not a source read

## values

constructor: key, max_consecutive_login_attempts=3, lock_interval=300 seconds
deprecated: user_name keyword, aliased to key
backing store: Redis hash

## how

The class carries no reference to the User doctype or to the login form; it is a generic "count failures against a key, lock the key past a threshold" primitive that the login flow happens to be the first caller of.
