"""In-app notifications (bell icon in Desk) for maintenance events.

These functions run in a **background worker**, not in the web request. They are queued
with ``frappe.enqueue(..., enqueue_after_commit=True)`` by the controllers, which means:

* the user's request returns immediately (sending mail/notifications can be slow),
* the job is queued only if the request's transaction committed — no notification for a
  change that was rolled back,
* the job loads the document from the database, so it sees the committed data.

A background job runs as the user who queued it. Notification Logs are system records, so
they are inserted with ignore_permissions inside Frappe's ``make_notification_logs``.
"""

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import make_notification_logs
from frappe.utils.user import get_users_with_role

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	Role,
)


def notify_request_decision(request_name: str) -> None:
	request = frappe.db.get_value(
		MAINTENANCE_REQUEST,
		request_name,
		["name", "status", "machine", "requested_by", "reviewed_by"],
		as_dict=True,
	)
	if not request or not request.requested_by:
		return

	_notify(
		users=[request.requested_by],
		subject=_("Maintenance Request {0} for machine {1} was {2}").format(
			request.name, request.machine, _(request.status)
		),
		document_type=MAINTENANCE_REQUEST,
		document_name=request.name,
		from_user=request.reviewed_by,
	)


def notify_technician_assignment(work_order_name: str, assigned_by: str | None = None) -> None:
	# A job runs later than the request that queued it and reads the database *now*.
	# Anything that describes the moment of queueing (who assigned the work) must therefore
	# be passed as an argument; reading `modified_by` here could return a later editor.
	work_order = frappe.db.get_value(
		MAINTENANCE_WORK_ORDER,
		work_order_name,
		["name", "machine", "assigned_technician"],
		as_dict=True,
	)
	if not work_order or not work_order.assigned_technician:
		return

	_notify(
		users=[work_order.assigned_technician],
		subject=_("Work Order {0} for machine {1} was assigned to you").format(
			work_order.name, work_order.machine
		),
		document_type=MAINTENANCE_WORK_ORDER,
		document_name=work_order.name,
		from_user=assigned_by,
		notification_type="Assignment",
		# The same assignment must not create a second notification when the job is retried.
		dedupe_on=["document_type", "document_name", "subject"],
	)


def notify_managers_about_disabled_technician(user: str, work_orders: list[str]) -> None:
	"""Queued by events/user.py when a technician account is disabled."""
	managers = get_users_with_role(Role.MANAGER)
	for work_order in work_orders:
		_notify(
			users=managers,
			subject=_("Technician {0} was disabled. Re-assign work order {1}.").format(user, work_order),
			document_type=MAINTENANCE_WORK_ORDER,
			document_name=work_order,
		)


def notify_machine_due(machine: dict, managers: list[str]) -> None:
	_notify(
		users=managers,
		# The due date is part of the subject, so dedupe_on gives "one reminder per machine per
		# due date": the daily job can run every day without spamming the same reminder.
		subject=_("Machine {0} ({1}) is due for maintenance on {2}").format(
			machine["name"], machine["machine_name"], frappe.format(machine["next_maintenance_date"], "Date")
		),
		document_type=MACHINE,
		document_name=machine["name"],
		dedupe_on=["document_type", "document_name", "subject"],
	)


def _notify(
	*,
	users: list[str],
	subject: str,
	document_type: str,
	document_name: str,
	from_user: str | None = None,
	notification_type: str = "Alert",
	dedupe_on: list[str] | None = None,
) -> None:
	if not users:
		return
	doc = {
		"type": notification_type,
		"subject": subject,
		"document_type": document_type,
		"document_name": document_name,
		"from_user": from_user,
	}
	if dedupe_on:
		doc["dedupe_on"] = dedupe_on
	make_notification_logs(frappe._dict(doc), users)
