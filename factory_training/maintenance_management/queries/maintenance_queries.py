"""Read-only queries for dashboards, reports and scheduled jobs.

Two ways to query with the Frappe Query Builder (both used below):

``frappe.qb.from_(Table)...``
    Plain pypika SQL builder. Fast and flexible (JOIN, CASE, GROUP BY ...), but it does
    **NOT** apply permissions. Use it for system code (scheduled jobs) or when you apply the
    permission rule yourself.

``frappe.qb.get_query(doctype, fields=..., filters=..., ignore_permissions=False)``
    Frappe's query engine. Returns a Query Builder object that already contains the
    user's permission conditions: Role Permissions, User Permissions and
    ``permission_query_conditions`` hooks (a technician only sees assigned work orders).
    You can keep chaining pypika methods on the result.

Frappe v16 note: SQL functions are not accepted as strings in ``fields``
(``"count(name) as total"`` raises an error). Use dict syntax ``{"COUNT": "*", "as": "total"}``
or Query Builder functions (``frappe.query_builder.functions.Count``).

Every function returns plain dicts/lists so callers (API, report, job) can serialise them.
None of them loops over documents and queries inside the loop (no N+1 queries).
"""

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Coalesce, Count, Sum
from frappe.utils import add_days, getdate, today

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	MAINTENANCE_WORK_ORDER_PART,
	MachineStatus,
	Role,
	WorkOrderStatus,
)


def datetime_range_filter(from_date: str | None, to_date: str | None) -> list | None:
	"""Filter for a **Datetime** column from two dates, including the whole ``to_date`` day.

	``["between", ["2026-11-01", "2026-11-30"]]`` on a Datetime column would stop at
	2026-11-30 00:00:00 and silently drop everything that happened during the last day.
	"""
	start = f"{from_date} 00:00:00" if from_date else None
	end = f"{to_date} 23:59:59.999999" if to_date else None
	if start and end:
		return ["between", [start, end]]
	if start:
		return [">=", start]
	if end:
		return ["<=", end]
	return None


# =========================================================================== system queries
def get_machines_due_for_maintenance(days_ahead: int, *, apply_permissions: bool = False) -> list[dict]:
	"""Machines whose next maintenance date is overdue or within ``days_ahead`` days.

	The scheduler calls this without a logged-in user, so by default permissions are not
	applied. The dashboard passes ``apply_permissions=True``: a user restricted to one
	Factory Location (User Permission) then only sees machines of that location.
	"""
	limit_date = add_days(today(), int(days_ahead or 0))
	return frappe.qb.get_query(
		MACHINE,
		fields=["name", "machine_name", "location", "status", "next_maintenance_date"],
		filters={
			"next_maintenance_date": ["<=", limit_date],
			"status": ["not in", MachineStatus.NOT_SERVICEABLE],
		},
		order_by="next_maintenance_date asc",
		ignore_permissions=not apply_permissions,
	).run(as_dict=True)


def get_active_technicians() -> list[dict]:
	"""Enabled users with the Maintenance Technician role: ``[{"name", "full_name"}]``."""
	User = frappe.qb.DocType("User")
	HasRole = frappe.qb.DocType("Has Role")
	return (
		frappe.qb.from_(User)
		.join(HasRole)
		.on((HasRole.parent == User.name) & (HasRole.parenttype == "User"))
		.select(User.name, User.full_name)
		.distinct()
		.where((HasRole.role == Role.TECHNICIAN) & (User.enabled == 1))
		.orderby(User.full_name)
		.run(as_dict=True)
	)


# =========================================================================== permission-aware
def count_by_status(doctype: str, filters: dict | None = None) -> dict[str, int]:
	"""``{"Open": 3, "Approved": 5, ...}`` for the documents the current user may read."""
	rows = frappe.qb.get_query(
		doctype,
		fields=["status", {"COUNT": "*", "as": "count"}],
		filters=filters or {},
		group_by="status",
		ignore_permissions=False,
	).run(as_dict=True)
	return {row.status: row.count for row in rows}


def get_cost_by_machine(
	from_date: str | None = None,
	to_date: str | None = None,
	machine_category: str | None = None,
	limit: int | None = None,
) -> list[dict]:
	"""Total maintenance cost per machine from **completed** work orders (docstatus = 1)."""
	WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
	Machine = frappe.qb.DocType(MACHINE)

	filters = {"docstatus": 1}
	if date_filter := datetime_range_filter(from_date, to_date):
		filters["actual_end_date"] = date_filter

	query = (
		frappe.qb.get_query(
			MAINTENANCE_WORK_ORDER,
			fields=["machine"],
			filters=filters,
			ignore_permissions=False,
		)
		# Extend the permission-aware query with a JOIN and aggregates.
		.join(Machine)
		.on(Machine.name == WorkOrder.machine)
		.select(
			Machine.machine_name,
			Machine.machine_category,
			Count(WorkOrder.name).as_("work_orders"),
			Sum(WorkOrder.total_labor_cost).as_("labor_cost"),
			Sum(WorkOrder.total_parts_cost).as_("parts_cost"),
			Sum(WorkOrder.total_cost).as_("total_cost"),
		)
		.groupby(WorkOrder.machine, Machine.machine_name, Machine.machine_category)
		.orderby(Sum(WorkOrder.total_cost), order=frappe.qb.desc)
	)
	if machine_category:
		query = query.where(Machine.machine_category == machine_category)
	if limit:
		query = query.limit(limit)
	return query.run(as_dict=True)


def get_technician_workload(from_date: str | None = None, to_date: str | None = None) -> list[dict]:
	"""Per technician: work orders by status and labor hours (conditional aggregation)."""
	WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)

	filters = {"assigned_technician": ["is", "set"], "docstatus": ["<", 2]}
	if date_filter := datetime_range_filter(from_date, to_date):
		filters["creation"] = date_filter

	def count_status(status: str, alias: str):
		# SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END) AS open
		return Sum(Case().when(WorkOrder.status == status, 1).else_(0)).as_(alias)

	return (
		frappe.qb.get_query(
			MAINTENANCE_WORK_ORDER,
			fields=["assigned_technician", "technician_name"],
			filters=filters,
			ignore_permissions=False,
		)
		.select(
			count_status(WorkOrderStatus.OPEN, "open"),
			count_status(WorkOrderStatus.IN_PROGRESS, "in_progress"),
			count_status(WorkOrderStatus.COMPLETED, "completed"),
			Count(WorkOrder.name).as_("total"),
			Coalesce(Sum(WorkOrder.labor_hours), 0).as_("labor_hours"),
		)
		.groupby(WorkOrder.assigned_technician, WorkOrder.technician_name)
		.orderby(Count(WorkOrder.name), order=frappe.qb.desc)
		.run(as_dict=True)
	)


def get_machine_history(machine: str) -> list[dict]:
	"""All completed and cancelled work orders for a machine, with parts used."""
	work_orders, _ = _get_machine_history_rows(machine, start=0, page_length=None)
	return work_orders


def get_machine_history_page(
	machine: str,
	start: int = 0,
	page_length: int = 20,
) -> tuple[list[dict], bool]:
	"""Return one page of completed and cancelled work orders and whether more remain."""
	start_offset = int(start)
	limit = int(page_length)

	if start_offset < 0:
		frappe.throw(_("start must be greater than or equal to 0"), frappe.ValidationError)
	if not (1 <= limit <= 100):
		frappe.throw(_("page_length must be between 1 and 100"), frappe.ValidationError)

	return _get_machine_history_rows(machine, start=start_offset, page_length=limit)


def _get_machine_history_rows(
	machine: str,
	*,
	start: int,
	page_length: int | None,
) -> tuple[list[dict], bool]:
	"""Load work orders and all their parts in two queries, with optional pagination."""
	rows = frappe.qb.get_query(
		MAINTENANCE_WORK_ORDER,
		fields=[
			"name",
			"maintenance_request",
			"maintenance_type",
			"status",
			"assigned_technician",
			"technician_name",
			"actual_start_date",
			"actual_end_date",
			"findings",
			"solution",
			"labor_hours",
			"total_labor_cost",
			"total_parts_cost",
			"total_cost",
		],
		filters={"machine": machine, "docstatus": ["in", [1, 2]]},
		order_by="actual_end_date desc",
		offset=start,
		limit=page_length + 1 if page_length is not None else None,
		ignore_permissions=False,
	).run(as_dict=True)

	has_more = page_length is not None and len(rows) > page_length
	work_orders = rows[:page_length] if page_length is not None else rows

	if not work_orders:
		return [], False

	Part = frappe.qb.DocType(MAINTENANCE_WORK_ORDER_PART)
	parts = (
		frappe.qb.from_(Part)
		.select(
			Part.parent,
			Part.spare_part,
			Part.part_name,
			Part.quantity,
			Part.unit_cost,
			Part.amount,
		)
		.where(Part.parenttype == MAINTENANCE_WORK_ORDER)
		.where(Part.parent.isin([wo.name for wo in work_orders]))
		.orderby(Part.idx)
		.run(as_dict=True)
	)
	parts_by_work_order: dict[str, list] = {}
	for part in parts:
		parts_by_work_order.setdefault(part.parent, []).append(part)

	for wo in work_orders:
		wo["parts"] = parts_by_work_order.get(wo.name, [])

	return work_orders, has_more


def get_dashboard_summary(days_ahead: int = 7) -> dict:
	"""Numbers for the dashboard. Each section is included only if the user may read it."""
	summary: dict = {"generated_on": str(getdate(today()))}

	if frappe.has_permission(MAINTENANCE_REQUEST, "read"):
		summary["requests_by_status"] = count_by_status(MAINTENANCE_REQUEST)

	if frappe.has_permission(MAINTENANCE_WORK_ORDER, "read"):
		summary["work_orders_by_status"] = count_by_status(MAINTENANCE_WORK_ORDER)
		month_start = getdate(today()).replace(day=1)
		cost_rows = get_cost_by_machine(from_date=str(month_start), to_date=today())
		summary["top_machines_by_cost_this_month"] = cost_rows[:5]
		summary["total_cost_this_month"] = sum(row.total_cost or 0 for row in cost_rows)

	if frappe.has_permission(MACHINE, "read"):
		summary["machines_due"] = get_machines_due_for_maintenance(days_ahead, apply_permissions=True)

	return summary
