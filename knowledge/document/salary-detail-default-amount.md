---
name: salary-detail-default-amount
description: On a Salary Slip, a structure earning row carries the full monthly rate in default_amount and the prorated value in amount, while an Additional Salary row without overwrite carries default_amount 0 and the flat value in amount and additional_amount.
product: hrms
---

# Salary Detail default_amount

## paths

hrms/payroll/doctype/salary_slip/salary_slip.py — SalarySlip.update_component_row
hrms/payroll/doctype/salary_detail/salary_detail.json — default_amount, additional_amount, additional_salary, statistical_component, do_not_include_in_total

## rules

MUST read the monthly rate of a structure component from `default_amount` on a row whose `additional_salary` is empty.
MUST read an Additional Salary row as a flat amount: `default_amount` is 0 and `amount` holds the value when overwrite is off.
MUST expect an Additional Salary with overwrite on to keep the structure `default_amount` and set `additional_amount` to the difference.
MUST filter `statistical_component` and `do_not_include_in_total` rows out before summing to gross.

## values

structure row: default_amount = rate, additional_amount = 0, amount = prorated by payment days
additional row, overwrite off: separate row, default_amount = 0, additional_amount = amount
additional row, overwrite on: replaces the structure row, additional_amount = amount - default_amount

## how

`update_component_row` reuses an existing row only for a structure component or an overwriting
Additional Salary; a non-overwriting Additional Salary appends its own row. A sheet that prorates
`default_amount` by days therefore covers structure rows only, and every Additional Salary row has to
be carried as its flat `amount`.
