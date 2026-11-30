# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Script Report: list of work orders with status chart and summary cards.

A Script Report is a Python function ``execute(filters)`` that returns
``columns, data, message, chart, report_summary``. Unlike a Query Report it can apply
permissions, run Python logic and draw charts.

Permissions: ``frappe.qb.get_query(..., ignore_permissions=False)`` adds the current user's
permission conditions, so a technician running this report only sees their own work orders.
"""

from collections import Counter

import frappe
from frappe import _

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.queries.maintenance_queries import datetime_range_filter

STATUS_ORDER = [
	WorkOrderStatus.DRAFT,
	WorkOrderStatus.OPEN,
	WorkOrderStatus.IN_PROGRESS,
	WorkOrderStatus.COMPLETED,
	WorkOrderStatus.CANCELLED,
]


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = get_data(filters)
	return get_columns(), data, None, get_chart(data), get_summary(data)


def get_columns():
	return [
		{
			"label": _("Work Order"),
			"fieldname": "name",
			"fieldtype": "Link",
			"options": MAINTENANCE_WORK_ORDER,
			"width": 150,
		},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{
			"label": _("Machine"),
			"fieldname": "machine",
			"fieldtype": "Link",
			"options": "Machine",
			"width": 110,
		},
		{"label": _("Machine Name"), "fieldname": "machine_name", "fieldtype": "Data", "width": 180},
		{"label": _("Type"), "fieldname": "maintenance_type", "fieldtype": "Data", "width": 100},
		{"label": _("Technician"), "fieldname": "technician_name", "fieldtype": "Data", "width": 140},
		{"label": _("Planned Start"), "fieldname": "planned_start_date", "fieldtype": "Date", "width": 110},
		{"label": _("Planned End"), "fieldname": "planned_end_date", "fieldtype": "Date", "width": 110},
		{"label": _("Actual End"), "fieldname": "actual_end_date", "fieldtype": "Datetime", "width": 160},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 120},
	]


def get_data(filters):
	query_filters = {}
	if date_filter := datetime_range_filter(filters.from_date, filters.to_date):
		query_filters["creation"] = date_filter
	for fieldname in ("status", "machine", "assigned_technician"):
		if filters.get(fieldname):
			query_filters[fieldname] = filters.get(fieldname)

	return frappe.qb.get_query(
		MAINTENANCE_WORK_ORDER,
		fields=[
			"name",
			"status",
			"machine",
			"machine_name",
			"maintenance_type",
			"technician_name",
			"planned_start_date",
			"planned_end_date",
			"actual_end_date",
			"total_cost",
		],
		filters=query_filters,
		order_by="creation desc",
		ignore_permissions=False,
	).run(as_dict=True)


def get_chart(data):
	counts = Counter(row.status for row in data)
	return {
		"data": {
			"labels": [_(s) for s in STATUS_ORDER],
			"datasets": [{"name": _("Work Orders"), "values": [counts.get(s, 0) for s in STATUS_ORDER]}],
		},
		"type": "bar",
		"height": 260,
	}


def get_summary(data):
	counts = Counter(row.status for row in data)
	open_work = counts[WorkOrderStatus.OPEN] + counts[WorkOrderStatus.IN_PROGRESS]
	return [
		{"label": _("Work Orders"), "value": len(data), "datatype": "Int", "indicator": "Blue"},
		{"label": _("Open / In Progress"), "value": open_work, "datatype": "Int", "indicator": "Orange"},
		{
			"label": _("Completed"),
			"value": counts[WorkOrderStatus.COMPLETED],
			"datatype": "Int",
			"indicator": "Green",
		},
		{
			"label": _("Completed Cost"),
			"value": sum(row.total_cost or 0 for row in data if row.status == WorkOrderStatus.COMPLETED),
			"datatype": "Currency",
			"indicator": "Green",
		},
	]
