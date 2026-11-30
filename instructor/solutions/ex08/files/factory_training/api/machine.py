"""Machine API (EX07 + EX08 permission checks).

GET /api/method/factory_training.api.machine.get_machine_history?machine=CNC-001&start=0&page_length=20
GET /api/v2/method/factory_training.api.machine.get_machine_history?machine=CNC-001
"""

import frappe
from frappe import _

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_WORK_ORDER,
	MAINTENANCE_WORK_ORDER_PART,
)

MAX_PAGE_LENGTH = 100


@frappe.whitelist(methods=["GET"])
def get_machine_history(machine: str, start: int = 0, page_length: int = 20) -> dict:
	"""Completed and cancelled work orders of one machine, newest first, with their parts."""
	if start < 0:
		frappe.throw(_("start must be 0 or greater."), frappe.ValidationError)
	if not 1 <= page_length <= MAX_PAGE_LENGTH:
		frappe.throw(
			_("page_length must be between 1 and {0}.").format(MAX_PAGE_LENGTH), frappe.ValidationError
		)

	# EX08 — check permissions explicitly, on the server, before reading anything:
	# 1. the machine itself: Role Permission + User Permissions (e.g. Factory Location).
	#    frappe.get_doc raises DoesNotExistError for an unknown machine.
	machine_doc = frappe.get_doc(MACHINE, machine)
	machine_doc.check_permission("read")
	# 2. the history is maintenance data: the caller must be allowed to read work orders.
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", throw=True)
	machine_name = machine_doc.machine_name

	# 3. row level: ignore_permissions=False applies the permission_query_conditions hook, so a
	#    technician only gets the work orders assigned to them. Ask for ONE extra row to know
	#    whether there is a next page.
	rows = frappe.qb.get_query(
		MAINTENANCE_WORK_ORDER,
		fields=[
			"name",
			"status",
			"maintenance_type",
			"maintenance_request",
			"technician_name",
			"actual_start_date",
			"actual_end_date",
			"labor_hours",
			"total_cost",
		],
		filters={"machine": machine, "docstatus": ["in", [1, 2]]},
		order_by="actual_end_date desc, name desc",
		limit=page_length + 1,
		offset=start,
		ignore_permissions=False,
	).run(as_dict=True)

	has_more = len(rows) > page_length
	rows = rows[:page_length]
	_attach_parts(rows)

	return {
		"machine": machine,
		"machine_name": machine_name,
		"start": start,
		"page_length": page_length,
		"has_more": has_more,
		"work_orders": rows,
	}


def _attach_parts(work_orders: list[dict]) -> None:
	"""Load the parts of ALL work orders with one query (not one query per work order)."""
	if not work_orders:
		return
	Part = frappe.qb.DocType(MAINTENANCE_WORK_ORDER_PART)
	parts = (
		frappe.qb.from_(Part)
		.select(Part.parent, Part.spare_part, Part.part_name, Part.quantity, Part.amount)
		.where(Part.parenttype == MAINTENANCE_WORK_ORDER)
		.where(Part.parent.isin([wo.name for wo in work_orders]))
		.orderby(Part.idx)
		.run(as_dict=True)
	)
	by_parent: dict[str, list] = {}
	for part in parts:
		by_parent.setdefault(part.pop("parent"), []).append(part)
	for wo in work_orders:
		wo["parts"] = by_parent.get(wo.name, [])
