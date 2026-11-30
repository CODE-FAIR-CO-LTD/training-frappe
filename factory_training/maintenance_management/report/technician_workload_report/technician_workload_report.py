# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Script Report: work orders and labor hours per technician.

Shows *conditional aggregation*: ``SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END)``
counts several statuses in one pass over the table (see get_technician_workload()).
"""

import frappe
from frappe import _

from factory_training.maintenance_management.queries.maintenance_queries import get_technician_workload


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = get_technician_workload(from_date=filters.from_date, to_date=filters.to_date)
	return get_columns(), data, None, get_chart(data)


def get_columns():
	return [
		{
			"label": _("Technician"),
			"fieldname": "assigned_technician",
			"fieldtype": "Link",
			"options": "User",
			"width": 220,
		},
		{"label": _("Name"), "fieldname": "technician_name", "fieldtype": "Data", "width": 160},
		{"label": _("Open"), "fieldname": "open", "fieldtype": "Int", "width": 90},
		{"label": _("In Progress"), "fieldname": "in_progress", "fieldtype": "Int", "width": 110},
		{"label": _("Completed"), "fieldname": "completed", "fieldtype": "Int", "width": 110},
		{"label": _("Total"), "fieldname": "total", "fieldtype": "Int", "width": 90},
		{"label": _("Labor Hours"), "fieldname": "labor_hours", "fieldtype": "Float", "width": 110},
	]


def get_chart(data):
	return {
		"data": {
			"labels": [row.technician_name or row.assigned_technician for row in data],
			"datasets": [
				{"name": _("Open"), "values": [row.open for row in data]},
				{"name": _("In Progress"), "values": [row.in_progress for row in data]},
				{"name": _("Completed"), "values": [row.completed for row in data]},
			],
		},
		"type": "bar",
		"barOptions": {"stacked": 1},
		"height": 280,
	}
