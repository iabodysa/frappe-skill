---
name: ksa-vat-removed
description: A v15 patch deletes erpnext's KSA VAT doctypes, print formats and report — the closest thing erpnext core ever shipped to ZATCA/VAT compliance — unless a separate "ksa" app is installed, so a plain erpnext site carries no Saudi VAT or ZATCA doctype at all.
triggers: ["zatca", "ZATCA", "KSA VAT", "KSA VAT Setting", "KSA VAT Purchase Account", "KSA VAT Sales Account", "delete_saudi_doctypes", "saudi arabia regional erpnext", "where is ksa vat in erpnext", "does erpnext have zatca e-invoicing"]
product: erpnext
---

# KSA VAT removed

## paths

erpnext/patches/v15_0/delete_saudi_doctypes.py — execute

## rules

MUST expect an erpnext site migrated through v15 to carry no KSA VAT Setting, KSA VAT Purchase Account or KSA VAT Sales Account DocType, no KSA POS Invoice or KSA VAT Invoice Print Format, and no KSA VAT Report; `delete_saudi_doctypes` force-deletes all of them during that migrate.
MUST check `frappe.get_installed_apps()` for an app literally named `ksa` before assuming Saudi VAT support is gone; the patch returns immediately when that app is installed, and the doctypes are left untouched only then.
NEVER answer a ZATCA or Saudi VAT compliance question from erpnext core; the patch's own message names the replacement as a separate community app (`8848digital/KSA`), and erpnext core ships no ZATCA e-invoicing of its own.

## how

Region Saudi Arabia support was never a small corner of erpnext core — VAT settings, VAT accounts, two VAT print formats and a VAT report — and v15 removed the whole set in one unconditional delete, leaving only a printed pointer to an external app. A site that still needs it has to install that app before migrating past this patch, not after.
