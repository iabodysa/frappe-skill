---
name: form-link-field
description: A Web Form's Link field renders client-side as an Autocomplete; a read-only one never gets an awesomplete instance, so validate throws on any value, including one prefilled from the URL, unless df.ignore_validation is set before set_default_values runs.
triggers: ["process_link_field", "get_link_options", "ControlAutoComplete", "Autocomplete", "Web Form Link field", "read-only Autocomplete", "ignore_validation", "set_default_values", "get_query_params", "web form prefill", "web form url prefill", "the link field prefilled from the url comes back empty", "why does my read-only link field lose its value on a web form", "the value i pass in the url is not making it into the web form", "a required field never lands even though the url has it", "new form query string field not filling in", "web form field shows an error after i pass a value in the link"]
product: frappe
---

# Web Form Link field

## paths

frappe/website/doctype/web_form/web_form.py — process_link_field, WebForm.load_form_data, get_link_options
frappe/public/js/frappe/web_form/webform_script.js — show_form, setup_fields
frappe/public/js/frappe/web_form/web_form.js — WebForm.make, WebForm.set_default_values
frappe/public/js/frappe/form/controls/base_input.js — BaseInput.refresh_input, BaseInput.can_write
frappe/public/js/frappe/form/controls/autocomplete.js — ControlAutoComplete.validate, ControlAutoComplete.setup_awesomplete
frappe/public/js/frappe/form/controls/base_control.js — BaseControl.validate_and_set_in_model
frappe/website/doctype/web_form/templates/web_form.html — the inline `frappe.init_client_script` definition

## rules

MUST read every Link field on a Web Form as rendered by an Autocomplete control, never a Link
control. `load_form_data` calls `process_link_field` for each Link field in `web_form_fields`, which
sets `field.fieldtype = "Autocomplete"` and `field.options = get_link_options(...)` on the field
metadata the page receives, unconditionally of read-only.

MUST read a read-only Autocomplete as never getting an `awesomplete` instance. `refresh_input` calls
`make_input()` — which is what runs `setup_awesomplete()` and creates `this.awesomplete` — only inside
the `can_write()` branch; a read-only field takes the other branch and is only ever rendered as static
text.

MUST read `ControlAutoComplete.validate` as unguarded against that case: it dereferences
`this.awesomplete._list` with no null check, so on a read-only field with no `ignore_validation` it
throws instead of returning the value or an empty string.

MUST read a value passed on the URL for such a field (`/<route>/new?<field>=<value>`) as lost by that
throw. `WebForm.set_default_values` merges `frappe.utils.get_query_params()` into the defaults and
calls `set_values()`, which reaches `validate()` for the field through
`validate_and_set_in_model`, and the throw happens before the value is ever written to the document.

MUST set `ignore_validation = 1` on the field's own df object — `frappe.web_form_doc.web_form_fields`
— from the web form's client script to keep a prefilled value. `validate()` checks
`this.df.ignore_validation` first and returns `value || ""` before it ever touches `this.awesomplete`.

NEVER describe the fix as needing to run "before the form builds". The client script runs inside
`WebForm.make()`, through the inline `frappe.init_client_script()` call, which fires AFTER
`super.make()` has already built the controls. Setting the flag there still works, because the
control holds the very same df object by reference, so a later mutation is visible to it. What the
fix must precede is `WebForm.set_default_values()`, which `webform_script.js`'s `show_form()` calls
only when `is_new`, and only after `make()` has already returned — that is the one call that reaches
the throwing `validate()`.

## values

process_link_field: sets fieldtype=Autocomplete, options=get_link_options(...) — for every Link field, read-only or not
read-only Autocomplete: make_input() never runs, this.awesomplete stays undefined
validate(), read-only, no ignore_validation: throws (TypeError from this.awesomplete._list)
validate(), read-only, ignore_validation=1: returns value || "" before touching awesomplete
client script run point: inside WebForm.make(), after super.make(), via frappe.init_client_script()
URL prefill call: WebForm.set_default_values(), called by webform_script.js's show_form() only when is_new, after make() has returned

## how

A Web Form never shows a Link control: every Link field is rewritten to an Autocomplete before the
page is built, so its client-side behaviour is Autocomplete's, not Link's. Read-only only changes
whether that Autocomplete ever gets wired up — `refresh_input`'s write branch is the only one that
calls `make_input`, so a read-only field is rendered once as static text and never builds an
`awesomplete` list at all.

That absence is what turns a value assignment into a crash rather than a rejection.
`ControlAutoComplete.validate` assumes `this.awesomplete` exists and reads `._list` off it with no
guard, so any assignment that reaches `validate` on a read-only field throws — including the one
`set_default_values` makes from the page's own query string. The field is left without the value the
URL named, because the assignment that would have set it never completes.

`ignore_validation` is checked first and returns before the crash, which is why it is the only way to
keep a prefilled value on a read-only Link-turned-Autocomplete field. It has no counterpart in the Web
Form Field schema, so it can only be set from a client script, directly onto the shared df object, at
any point before `set_default_values` runs — not "before the form is built", since the client script
itself runs during `make()`, after the controls already exist.
