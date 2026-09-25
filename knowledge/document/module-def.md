---
name: module-def
description: Module Def fills app_name automatically only when it is empty and the module is not custom, and before_rename throws for any non-custom module.
triggers: ["Module Def", "module app_name", "module rename blocked"]
product: frappe
---

# Module def

## paths

frappe/core/doctype/module_def/module_def.py — validate, on_update, before_rename

## rules

MUST expect validate to set app_name only when it is empty and the module is not custom; an explicitly set app_name is never overwritten.
MUST expect on_update, in developer_mode and for a non-custom module, to clear the site cache and keep modules.txt in sync.
NEVER expect a non-custom module to be renamed; before_rename throws "Only Custom Modules can be renamed." for anything but a custom module.
