"""Preventive maintenance plans -> preventive work orders (EX20 reference solution)."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate

from factory_training.maintenance_management.constants import (
	MAINTENANCE_WORK_ORDER,
	MaintenanceType,
	WorkOrderStatus,
)
from factory_training.maintenance_management.services.maintenance_service import (
	assign_technician,
	atomic,
)

PLAN = "Preventive Maintenance Plan"


def create_due_work_orders(as_of: str | None = None) -> dict:
	"""System job: create the work orders of every plan that is due. One savepoint per plan."""
	as_of = getdate(as_of)
	result = {"created": [], "failed": []}

	plans = frappe.get_all(
		PLAN,
		filters={"is_active": 1},
		fields=["name", "next_due_date", "lead_days", "last_work_order"],
		order_by="next_due_date asc",
	)
	for plan in plans:
		if add_days(plan.next_due_date, -(plan.lead_days or 0)) > as_of:
			continue  # not due yet
		if _has_active_work_order(plan.last_work_order):
			continue  # previous work order not finished -> do not create a second one

		try:
			work_order = _create_work_order_for_plan(plan.name)  # @atomic = savepoint per plan
			result["created"].append(work_order.name)
		except Exception:
			result["failed"].append(plan.name)
			frappe.log_error(
				title=f"Preventive work order could not be created for plan {plan.name}",
				reference_doctype=PLAN,
				reference_name=plan.name,
			)
	return result


def generate_work_order(plan_name: str) -> tuple[Document, bool]:
	"""Manual trigger by a planner. Idempotent: returns (work_order, created)."""
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "create", throw=True)
	plan = frappe.get_doc(PLAN, plan_name)
	plan.check_permission("read")

	if _has_active_work_order(plan.last_work_order):
		return frappe.get_doc(MAINTENANCE_WORK_ORDER, plan.last_work_order), False
	return _create_work_order_for_plan(plan.name), True


@atomic
def _create_work_order_for_plan(plan_name: str) -> Document:
	# Lock the plan row: two job runs (or a job and a manager's click) cannot both create
	# a work order for the same due date.
	plan = frappe.get_doc(PLAN, plan_name, for_update=True)
	due_date = plan.next_due_date

	work_order = frappe.get_doc(
		{
			"doctype": MAINTENANCE_WORK_ORDER,
			"machine": plan.machine,
			"maintenance_type": MaintenanceType.PREVENTIVE,
			"planned_start_date": due_date,
			"planned_end_date": due_date,
			"work_description": plan.task_description,
		}
	).insert()  # controller validation (machine serviceable, ...) runs as usual

	if plan.default_technician:
		work_order = assign_technician(work_order.name, plan.default_technician)

	# Move the plan forward in the SAME savepoint: if anything above fails, the plan keeps
	# its due date and will be retried tomorrow.
	plan.last_work_order = work_order.name
	plan.next_due_date = add_days(due_date, plan.interval_days)
	plan.flags.ignore_permissions = True  # system bookkeeping after a permitted action
	plan.save()
	return work_order


def _has_active_work_order(work_order_name: str | None) -> bool:
	if not work_order_name:
		return False
	return bool(
		frappe.db.exists(
			MAINTENANCE_WORK_ORDER,
			{"name": work_order_name, "docstatus": 0, "status": ["in", WorkOrderStatus.ACTIVE]},
		)
	)
