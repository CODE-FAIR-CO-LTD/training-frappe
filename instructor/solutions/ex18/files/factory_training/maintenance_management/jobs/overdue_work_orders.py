"""Weekly notifications about overdue work orders (EX18 reference solution).

Flow (same pattern as jobs/maintenance_reminders.py):

    hooks.py scheduler_events["weekly"]
        -> send_overdue_work_order_notifications()     (scheduler: query + enqueue only)
            -> create_overdue_notifications(names)     (background job, queue "long")
                -> notify_overdue_work_order(...)      (one savepoint per work order)
"""

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import make_notification_logs
from frappe.utils import today
from frappe.utils.user import get_users_with_role

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, Role, WorkOrderStatus

OVERDUE_STATUSES = (WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS)
FIELDS = ["name", "machine", "machine_name", "assigned_technician", "planned_end_date"]


def get_overdue_work_orders() -> list[dict]:
	"""Released work (Open / In Progress) whose planned end date has passed.

	Draft work orders are not released to anybody yet, so nobody is late with them.
	System query (scheduler, no user): permissions are intentionally not applied.
	"""
	return frappe.get_all(
		MAINTENANCE_WORK_ORDER,
		filters={
			"docstatus": 0,
			"status": ["in", OVERDUE_STATUSES],
			"planned_end_date": ["<", today()],
		},
		fields=FIELDS,
		order_by="planned_end_date asc",
	)


def send_overdue_work_order_notifications() -> None:
	"""Scheduler entry point (weekly). Keep it quick: find the work, queue one job."""
	overdue = get_overdue_work_orders()
	if not overdue:
		return

	frappe.enqueue(
		"factory_training.maintenance_management.jobs.overdue_work_orders.create_overdue_notifications",
		queue="long",
		job_id=f"factory_training::overdue_work_orders::{today()}",
		deduplicate=True,
		work_order_names=[row.name for row in overdue],
	)


def create_overdue_notifications(work_order_names: list[str]) -> dict:
	"""Background job: notify managers + the assigned technician about each overdue work order."""
	managers = get_users_with_role(Role.MANAGER)
	result = {"notified": 0, "failed": 0}

	# One query for all work orders (not one per name).
	work_orders = frappe.get_all(
		MAINTENANCE_WORK_ORDER, filters={"name": ["in", work_order_names]}, fields=FIELDS
	)
	for work_order in work_orders:
		frappe.db.savepoint("overdue_work_order")
		try:
			notify_overdue_work_order(work_order, managers)
			result["notified"] += 1
		except Exception:
			frappe.db.rollback(save_point="overdue_work_order")
			result["failed"] += 1
			frappe.log_error(
				title=f"Overdue notification failed for work order {work_order.name}",
				reference_doctype=MAINTENANCE_WORK_ORDER,
				reference_name=work_order.name,
			)
	return result


def notify_overdue_work_order(work_order: dict, managers: list[str]) -> None:
	users = list(managers)
	if work_order.get("assigned_technician"):
		users.append(work_order["assigned_technician"])

	notification = frappe._dict(
		type="Alert",
		# The planned end date is part of the subject, so dedupe_on means "once per work order
		# per due date": the weekly job can run again without repeating itself.
		subject=_("Work Order {0} for machine {1} is overdue (planned end {2})").format(
			work_order["name"], work_order["machine"], frappe.format(work_order["planned_end_date"], "Date")
		),
		document_type=MAINTENANCE_WORK_ORDER,
		document_name=work_order["name"],
		dedupe_on=["document_type", "document_name", "subject"],
	)
	make_notification_logs(notification, list(dict.fromkeys(users)))  # unique users, keep order
