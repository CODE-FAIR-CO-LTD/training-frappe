"""EX17 — optimised get_machine_overview() (reference solution).

Before: 1 + 4 x N queries (one query per machine per number).
After:  2 queries, whatever the number of machines:

    1. the machines (filtered, sorted)
    2. ALL work-order statistics of those machines, grouped by machine, with
       conditional aggregation (SUM/MAX of CASE WHEN ...)

The rows are then matched in Python with a dict. Looping in Python is cheap; a database
round trip per loop iteration is what made the original slow.
"""

import frappe
from frappe.query_builder import Case
from frappe.query_builder.functions import Max, Sum
from frappe.utils import cint, flt

from factory_training.maintenance_management.constants import MACHINE, MAINTENANCE_WORK_ORDER, WorkOrderStatus


def get_machine_overview(location: str | None = None) -> list[dict]:
	filters = {"location": location} if location else {}
	machines = frappe.get_all(MACHINE, filters=filters, fields=["name", "machine_name"], order_by="name asc")
	if not machines:
		return []  # never send "IN ()" to the database

	WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
	is_open = (WorkOrder.docstatus == 0) & WorkOrder.status.isin(WorkOrderStatus.ACTIVE)
	is_completed = WorkOrder.docstatus == 1

	stats = (
		frappe.qb.from_(WorkOrder)
		.select(
			WorkOrder.machine,
			Sum(Case().when(is_open, 1).else_(0)).as_("open_work_orders"),
			Sum(Case().when(is_completed, 1).else_(0)).as_("completed_work_orders"),
			Sum(Case().when(is_completed, WorkOrder.total_cost).else_(0)).as_("total_cost"),
			# CASE without ELSE returns NULL for other rows; MAX ignores NULLs.
			Max(Case().when(is_completed, WorkOrder.actual_end_date)).as_("last_completed_on"),
		)
		.where(WorkOrder.machine.isin([m.name for m in machines]))
		.where(WorkOrder.docstatus < 2)  # cancelled work orders never count
		.groupby(WorkOrder.machine)
		.run(as_dict=True)
	)
	stats_by_machine = {row.machine: row for row in stats}

	overview = []
	for machine in machines:  # no query inside this loop
		row = stats_by_machine.get(machine.name) or frappe._dict()
		overview.append(
			{
				"machine": machine.name,
				"machine_name": machine.machine_name,
				"open_work_orders": cint(row.get("open_work_orders")),
				"completed_work_orders": cint(row.get("completed_work_orders")),
				"total_cost": flt(row.get("total_cost")),
				"last_completed_on": row.get("last_completed_on"),
			}
		)
	return overview
