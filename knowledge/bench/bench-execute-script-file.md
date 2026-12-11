---
name: bench-execute-script-file
description: bench execute evaluates its argument as an expression when the dotted path is not an installed app, so exec(open(path).read(), {}) runs a script file; without the explicit dict, top-level functions of the script cannot call each other.
product: frappe
---

# bench execute with a script file

## paths

frappe/commands/utils.py — execute
frappe/__init__.py — get_attr

## rules

MUST pass a fresh globals dict — `exec(open(path).read(), {})` — when a script file defines functions that call each other.
MUST put names the script needs, such as `frappe` or an input list, into that dict or import them inside the script.
NEVER expect a module outside an installed app to load through a dotted path; get_attr refuses it as an app that is not installed.

## how

`execute` first calls `frappe.get_attr(method)`, which raises AppNotInstalledError for any first
segment that is not an installed app. The except branch compiles the same text in eval mode and
evaluates it with the command's own globals and a snapshot of its locals. A bare `exec(source)` then
binds top-level definitions into that snapshot, while each function looks names up in the command
module's globals, so the first call from one script function to another raises NameError. An
explicit dict becomes the globals of every function the script defines.
