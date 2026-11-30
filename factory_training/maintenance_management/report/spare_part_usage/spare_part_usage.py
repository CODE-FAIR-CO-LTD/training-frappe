# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Script Report: spare part consumption of COMPLETED work orders (EX12 reference solution).

One row per spare part, aggregated in the database (SUM / COUNT DISTINCT ... GROUP BY),
so the database returns as many rows as there are parts — not one row per work order line.

Permissions: plain Query Builder does not apply row-level permissions. That is acceptable
here because the report's roles (Manager, Auditor, System Manager) may read every work
order anyway. If technicians ever need this report, build the work-order side with
``frappe.qb.get_query(..., ignore_permissions=False)`` instead.
"""

import frappe
from frappe import _
from frappe.query_builder.functions import Count, Sum

from factory_training.maintenance_management.constants import (
	MAINTENANCE_WORK_ORDER,
	MAINTENANCE_WORK_ORDER_PART,
	SPARE_PART,
)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = get_data(filters)
	return get_columns(), data, None, get_chart(data)


def get_columns():
	return [
		{
			"label": _("Spare Part"),
			"fieldname": "spare_part",
			"fieldtype": "Link",
			"options": SPARE_PART,
			"width": 140,
		},
		{"label": _("Part Name"), "fieldname": "part_name", "fieldtype": "Data", "width": 220},
		{"label": _("UOM"), "fieldname": "unit_of_measure", "fieldtype": "Data", "width": 80},
		{"label": _("Total Quantity"), "fieldname": "total_quantity", "fieldtype": "Float", "width": 120},
		{"label": _("Total Amount"), "fieldname": "total_amount", "fieldtype": "Currency", "width": 140},
		{"label": _("Work Orders"), "fieldname": "work_orders", "fieldtype": "Int", "width": 110},
	]


def get_data(filters):
	WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
	Part = frappe.qb.DocType(MAINTENANCE_WORK_ORDER_PART)
	SparePart = frappe.qb.DocType(SPARE_PART)

	query = (
		frappe.qb.from_(Part)
		.join(WorkOrder)
		.on((WorkOrder.name == Part.parent) & (Part.parenttype == MAINTENANCE_WORK_ORDER))
		.join(SparePart)
		.on(SparePart.name == Part.spare_part)
		.select(
			Part.spare_part,
			SparePart.part_name,
			SparePart.unit_of_measure,
			Sum(Part.quantity).as_("total_quantity"),
			Sum(Part.amount).as_("total_amount"),
			Count(WorkOrder.name).distinct().as_("work_orders"),
		)
		.where(WorkOrder.docstatus == 1)  # Completed only: drafts may still change, cancelled must not count
		.groupby(Part.spare_part, SparePart.part_name, SparePart.unit_of_measure)
		.orderby(Sum(Part.amount), order=frappe.qb.desc)
		.orderby(Part.spare_part)
	)

	# actual_end_date is a Datetime: include the whole to_date day (see datetime_range_filter()).
	if filters.from_date:
		query = query.where(WorkOrder.actual_end_date >= f"{filters.from_date} 00:00:00")
	if filters.to_date:
		query = query.where(WorkOrder.actual_end_date <= f"{filters.to_date} 23:59:59.999999")
	if filters.spare_part:
		query = query.where(Part.spare_part == filters.spare_part)

	return query.run(as_dict=True)


def get_chart(data):
	top = data[:10]
	return {
		"data": {
			"labels": [row.spare_part for row in top],
			"datasets": [{"name": _("Total Amount"), "values": [row.total_amount or 0 for row in top]}],
		},
		"type": "bar",
		"fieldtype": "Currency",
		"height": 280,
	}
