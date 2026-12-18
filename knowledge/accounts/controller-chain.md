---
name: controller-chain
description: Every ERPNext transaction controller sits on one inheritance line — StatusUpdater, TransactionBase, AccountsController, StockController, then Selling or Subcontracting and Buying — so a hook overridden low in the line runs for every doctype above it.
triggers: ["erpnext controller chain", "AccountsController", "StockController", "SellingController", "BuyingController", "TransactionBase", "StatusUpdater", "SubcontractingController", "which class does sales invoice inherit", "where is validate for every erpnext transaction", "extend_doctype_class sales invoice", "override erpnext controller method", "journal entry payment entry base class"]
product: erpnext
---

# Controller chain

## paths

erpnext/controllers/status_updater.py — StatusUpdater
erpnext/utilities/transaction_base.py — TransactionBase
erpnext/controllers/accounts_controller.py — AccountsController
erpnext/controllers/stock_controller.py — StockController
erpnext/controllers/selling_controller.py — SellingController
erpnext/controllers/subcontracting_controller.py — SubcontractingController
erpnext/controllers/buying_controller.py — BuyingController
erpnext/accounts/doctype/sales_invoice/sales_invoice.py — SalesInvoice
erpnext/accounts/doctype/journal_entry/journal_entry.py — JournalEntry
erpnext/accounts/doctype/payment_entry/payment_entry.py — PaymentEntry
erpnext/stock/doctype/stock_entry/stock_entry.py — StockEntry

## rules

MUST read the line from the bottom: `StatusUpdater` extends `Document`, `TransactionBase` extends `StatusUpdater`, `AccountsController` extends `TransactionBase`, `StockController` extends `AccountsController`.
MUST expect `SellingController` to extend `StockController` directly, and `BuyingController` to extend `SubcontractingController`, which extends `StockController`.
MUST expect Sales Order, Quotation, Delivery Note and Sales Invoice to sit on `SellingController`, and Purchase Order, Purchase Receipt and Purchase Invoice on `BuyingController`.
MUST expect Journal Entry, Payment Entry and Period Closing Voucher to sit on `AccountsController` with no stock layer, and Stock Entry and Stock Reconciliation on `StockController`.
MUST place a change to one doctype in that doctype's own class or through `extend_doctype_class`, because a method changed on a shared controller runs for every doctype above it in the line.
MUST look for a behaviour in the lowest class that defines it before reading the doctype file, because the doctype file often only calls up the line.

## values

line: Document, StatusUpdater, TransactionBase, AccountsController, StockController
selling: StockController, SellingController
buying: StockController, SubcontractingController, BuyingController
on AccountsController only: Journal Entry, Payment Entry, Period Closing Voucher
on StockController: Stock Entry, Stock Reconciliation
on SellingController: Quotation, Sales Order, Delivery Note, Sales Invoice
on BuyingController: Purchase Order, Purchase Receipt, Purchase Invoice

## how

The doctype file of an ERPNext transaction is the thin end. Totals, taxes, party accounts, advances and status percentages are written once in the shared classes and reached through `super()`, so a question about why an invoice computed a value is usually answered two or three classes down. The same fact makes the shared classes the most dangerous place to change: an override that fixes Sales Invoice also changes Purchase Invoice, Delivery Note and every other doctype that inherits it.
