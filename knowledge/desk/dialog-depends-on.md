---
name: dialog-depends-on
description: A Dialog field's depends_on eval reads the dialog's own values as doc and re-runs after every dialog set_value and set_values, so a dialog field hidden until a server response fills it takes depends_on eval:doc.<field> and never set_df_property hidden; reqd is still checked on a field depends_on hides.
product: frappe
---

# Dialog depends_on

## paths

frappe/public/js/frappe/ui/field_group.js — make, get_values, set_value, set_values
frappe/public/js/frappe/form/layout.js — refresh_dependency, evaluate_depends_on_value
frappe/public/js/frappe/form/controls/base_control.js — get_status, get_value, toggle
frappe/public/js/frappe/model/perm.js — get_field_display_status

## rules

MUST declare a dialog field's conditional visibility as `depends_on: 'eval:doc.<fieldname>'` in the field definition; `doc` is the dialog's `get_values(true)`.
MUST expect `dialog.set_values` and `dialog.set_value` to run `refresh_dependency` after each value, so a value filled from a server response shows or hides its own field with no further call.
MUST expect a read-only or hidden dialog field to return `this.value || undefined` from `get_value`, so `eval:doc.<field>` hides it at 0, empty or null.
MUST expect `get_values` to refuse with Missing Values Required on a `reqd` field that `depends_on` or `hidden` hides; neither flag exempts it.
NEVER put `hidden: 1` on a field that carries `depends_on`; `hidden` and `hidden_due_to_dependency` are separate flags and either one alone hides the field.
MUST expect `set_df_property(field, 'hidden', 0)` and `control.toggle(true)` to leave a field that `depends_on` hides still hidden.

## how

`toggle(show)` writes `df.hidden`; `refresh_dependency` writes `df.hidden_due_to_dependency`; the dialog branch of `get_status` returns None on either. The input change listener bound in `make` re-evaluates after a 100 ms debounce, while `set_value` re-evaluates at once.
