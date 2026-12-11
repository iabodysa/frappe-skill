---
name: dangling-doctype-link
description: After a DocType is retired, DocType Link rows (custom Connections) and Custom Field rows whose options still name it must be zero, and the removal of a dangling row goes through the framework delete.
triggers: ["retire doctype", "dangling DocType Link", "link_doctype no longer exists", "Connections still show deleted doctype", "open_count DoesNotExistError", "No permission for DocType popup", "Customize Form save fails after doctype removed", "check after removing a doctype"]
product: frappe
---

# Dangling DocType Link after a retire

## paths

frappe/core/doctype/doctype_link/doctype_link.json — link_doctype
frappe/custom/doctype/custom_field/custom_field.json — options
frappe/model/delete_doc.py — delete_doc
frappe/desk/notifications.py — get_notifications_for_doctypes

## rules

MUST make the count below zero after every DocType retire and add it to the retire script's after-checks.
MUST remove a dangling row through `frappe.get_doc("DocType Link", <name>).delete()` and never through a raw delete.
MUST hand the delete to the session that owns production as one ready command.

```
select l.name, l.parent, l.link_doctype from `tabDocType Link` l left join `tabDocType` d on d.name = l.link_doctype where d.name is null
```

MUST make the count of this second query zero after every DocType retire, because a Link, Table or Table MultiSelect custom field keeps the retired name in `options` and the form that carries the field still asks for that DocType. — policy, not a source read
MUST remove such a field through `frappe.delete_doc("Custom Field", <name>)` and never through a raw delete.

```
select c.name, c.dt, c.fieldname, c.options from `tabCustom Field` c left join `tabDocType` d on d.name = c.options where c.fieldtype in ('Link', 'Table', 'Table MultiSelect') and d.name is null
```

## how

A Connections row stores the retired name in `link_doctype`. The form reads open counts for every linked DocType, so the missing DocType fails for every user who loads the form.

Unverified: the exact error text seen (a `DoesNotExistError` from `open_count` and a "No permission for DocType" popup) and the claim that Customize Form save fails while the row exists; both come from a production incident, not from a source read.
