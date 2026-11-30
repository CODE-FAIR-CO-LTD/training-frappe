"""Maintenance cost calculations.

Why a separate module for arithmetic?
    * The same formulas are needed by the Work Order controller (to store totals), by
      tests (to check them) and could be needed by a "what-if" API later. One
      implementation = one place to fix a rounding bug.
    * The functions are almost pure: they read values from a document and write results
      back. They never save, commit or check permissions, so they are trivial to test.

Formulas
    row.amount         = row.quantity * row.unit_cost
    total_parts_cost   = sum(row.amount)
    total_labor_cost   = (labor_hours + overtime_hours * OVERTIME_MULTIPLIER) * labor_rate
    total_cost         = total_labor_cost + total_parts_cost
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.utils import flt

from factory_training.maintenance_management.constants import SPARE_PART

# EX10: overtime is paid at 150 % of the normal labor rate. A named constant instead of a
# "magic number" 1.5 inside the formula: readers see what it means, tests can refer to it.
OVERTIME_MULTIPLIER = 1.5

if TYPE_CHECKING:
	from factory_training.maintenance_management.doctype.maintenance_work_order.maintenance_work_order import (
		MaintenanceWorkOrder,
	)


def calculate_line_amount(quantity: float, unit_cost: float, precision: int | None = None) -> float:
	return flt(flt(quantity) * flt(unit_cost), precision)


def set_unit_costs_from_master(doc: "MaintenanceWorkOrder") -> None:
	"""Copy each part's standard cost into rows that are new or whose part changed.

	* The price is a *snapshot*: if the Spare Part's standard cost changes next month, the
	  cost of work that was already recorded must not change.
	* The value always comes from the server. A client cannot send ``unit_cost: 0`` to hide
	  costs, because new rows are always overwritten here.
	* All parts are fetched with **one** query (not one query per row — the N+1 problem).
	"""
	part_names = list({row.spare_part for row in doc.get("parts") if row.spare_part})
	if not part_names:
		return

	parts = {
		p.name: p
		for p in frappe.get_all(
			SPARE_PART,
			filters={"name": ["in", part_names]},
			fields=["name", "standard_cost", "is_active"],
		)
	}

	for row in doc.get("parts"):
		part = parts.get(row.spare_part)
		if not part:
			continue  # link validation already reported the missing part

		previous_row = getattr(row, "_doc_before_save", None)
		is_new_or_changed = previous_row is None or previous_row.spare_part != row.spare_part

		if is_new_or_changed:
			if not part.is_active:
				frappe.throw(
					_("Row #{0}: Spare Part {1} is inactive and cannot be used.").format(
						row.idx, frappe.bold(row.spare_part)
					),
					title=_("Inactive Spare Part"),
				)
			row.unit_cost = part.standard_cost


def calculate_maintenance_cost(doc: "MaintenanceWorkOrder") -> None:
	"""Calculate row amounts and all cost totals of a work order *in memory*.

	The caller saves the document. This function never calls ``save()`` or ``commit()``.
	"""
	total_parts_cost = 0.0
	for row in doc.get("parts"):
		row.amount = calculate_line_amount(row.quantity, row.unit_cost, row.precision("amount"))
		total_parts_cost += row.amount

	doc.total_parts_cost = flt(total_parts_cost, doc.precision("total_parts_cost"))
	paid_hours = flt(doc.labor_hours) + flt(doc.get("overtime_hours")) * OVERTIME_MULTIPLIER
	doc.total_labor_cost = flt(paid_hours * flt(doc.labor_rate), doc.precision("total_labor_cost"))
	doc.total_cost = flt(doc.total_labor_cost + doc.total_parts_cost, doc.precision("total_cost"))
