# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Script Report: every completed or cancelled work order of one machine, with parts.

The data comes from ``get_machine_history()``, which loads all work orders and all their
parts with exactly two queries (no query per work order).
"""

import frappe
from frappe import _

from factory_training.maintenance_management.constants import MACHINE, MAINTENANCE_WORK_ORDER
from factory_training.maintenance_management.queries.maintenance_queries import get_machine_history


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.machine:
		return get_columns(), []

	frappe.has_permission(MACHINE, "read", filters.machine, throw=True)
	rows = []
	for wo in get_machine_history(filters.machine):
		rows.append(
			frappe._dict(
				wo,
				parts_used=", ".join(
					f"{p.spare_part} x {frappe.format(p.quantity, 'Float')}" for p in wo["parts"]
				),
			)
		)
	return get_columns(), rows, get_message(filters.machine, rows)


def get_columns():
	return [
		{
			"label": _("Work Order"),
			"fieldname": "name",
			"fieldtype": "Link",
			"options": MAINTENANCE_WORK_ORDER,
			"width": 150,
		},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Type"), "fieldname": "maintenance_type", "fieldtype": "Data", "width": 100},
		{
			"label": _("Request"),
			"fieldname": "maintenance_request",
			"fieldtype": "Link",
			"options": "Maintenance Request",
			"width": 140,
		},
		{"label": _("Technician"), "fieldname": "technician_name", "fieldtype": "Data", "width": 130},
		{"label": _("Finished"), "fieldname": "actual_end_date", "fieldtype": "Datetime", "width": 160},
		{"label": _("Findings"), "fieldname": "findings", "fieldtype": "Data", "width": 220},
		{"label": _("Solution"), "fieldname": "solution", "fieldtype": "Data", "width": 220},
		{"label": _("Parts Used"), "fieldname": "parts_used", "fieldtype": "Data", "width": 220},
		{"label": _("Labor Hours"), "fieldname": "labor_hours", "fieldtype": "Float", "width": 100},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 120},
	]


def get_message(machine, rows):
	completed = [r for r in rows if r.status == "Completed"]
	total = sum(r.total_cost or 0 for r in completed)
	return _("{0}: {1} completed work orders, total cost {2}").format(
		frappe.bold(machine), len(completed), frappe.format(total, "Currency")
	)
