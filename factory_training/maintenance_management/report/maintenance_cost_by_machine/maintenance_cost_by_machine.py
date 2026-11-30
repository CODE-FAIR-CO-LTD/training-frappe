# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Script Report: aggregated maintenance cost per machine (GROUP BY in the database).

Aggregation happens in SQL (SUM/COUNT ... GROUP BY machine), not in Python: the database
returns one row per machine instead of every work order.
"""

import frappe
from frappe import _

from factory_training.maintenance_management.queries.maintenance_queries import get_cost_by_machine


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = get_cost_by_machine(
		from_date=filters.from_date,
		to_date=filters.to_date,
		machine_category=filters.machine_category,
	)
	return get_columns(), data, None, get_chart(data)


def get_columns():
	return [
		{
			"label": _("Machine"),
			"fieldname": "machine",
			"fieldtype": "Link",
			"options": "Machine",
			"width": 120,
		},
		{"label": _("Machine Name"), "fieldname": "machine_name", "fieldtype": "Data", "width": 200},
		{
			"label": _("Category"),
			"fieldname": "machine_category",
			"fieldtype": "Link",
			"options": "Machine Category",
			"width": 140,
		},
		{"label": _("Work Orders"), "fieldname": "work_orders", "fieldtype": "Int", "width": 110},
		{"label": _("Labor Cost"), "fieldname": "labor_cost", "fieldtype": "Currency", "width": 130},
		{"label": _("Parts Cost"), "fieldname": "parts_cost", "fieldtype": "Currency", "width": 130},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 130},
	]


def get_chart(data):
	top = data[:10]
	return {
		"data": {
			"labels": [row.machine for row in top],
			"datasets": [
				{"name": _("Labor Cost"), "values": [row.labor_cost or 0 for row in top]},
				{"name": _("Parts Cost"), "values": [row.parts_cost or 0 for row in top]},
			],
		},
		"type": "bar",
		"barOptions": {"stacked": 1},
		"fieldtype": "Currency",
		"height": 280,
	}
