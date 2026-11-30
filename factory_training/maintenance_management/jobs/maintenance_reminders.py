"""Scheduled preventive-maintenance reminders.

Flow
    hooks.py ``scheduler_events["daily"]``
        -> send_upcoming_maintenance_reminders()      (scheduler process, must be quick)
            -> frappe.enqueue(create_maintenance_reminders, ...)   (one background job)
                -> notify each due machine; errors are logged per machine

Why two functions?
    The scheduler runs *every* app's scheduled events in sequence. A scheduled function
    should only decide *whether* there is work and queue it. The actual work runs in a
    background worker (queue "long"), where a timeout or failure does not delay other
    scheduled events.

Test it without waiting a day:
    bench --site factory-training.localhost execute \
        factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders
"""

import frappe
from frappe.utils import today
from frappe.utils.user import get_users_with_role

from factory_training.maintenance_management.constants import MAINTENANCE_SETTINGS, Role
from factory_training.maintenance_management.jobs.notifications import notify_machine_due
from factory_training.maintenance_management.queries.maintenance_queries import (
	get_machines_due_for_maintenance,
)


def send_upcoming_maintenance_reminders() -> None:
	"""Scheduler entry point. Finds due machines and queues ONE job for all of them."""
	settings = frappe.get_cached_doc(MAINTENANCE_SETTINGS)
	if not settings.enable_maintenance_reminders:
		return

	machines = get_machines_due_for_maintenance(days_ahead=settings.reminder_days_before)
	if not machines:
		return

	frappe.enqueue(
		"factory_training.maintenance_management.jobs.maintenance_reminders.create_maintenance_reminders",
		queue="long",
		# job_id + deduplicate: if yesterday's job is somehow still queued or running, do not
		# queue a second copy of the same work.
		job_id=f"factory_training::maintenance_reminders::{today()}",
		deduplicate=True,
		machine_names=[m.name for m in machines],
	)


def create_maintenance_reminders(machine_names: list[str]) -> dict:
	"""Background job: create one notification per due machine for every Maintenance Manager."""
	managers = get_users_with_role(Role.MANAGER)
	result = {"notified": 0, "failed": 0}
	if not managers:
		return result

	machines = frappe.get_all(
		"Machine",
		filters={"name": ["in", machine_names]},
		fields=["name", "machine_name", "next_maintenance_date"],
	)
	for machine in machines:
		# A savepoint per machine: if one machine fails half-way, undo only that machine's
		# writes and keep the reminders that were already created for the others.
		frappe.db.savepoint("machine_reminder")
		try:
			notify_machine_due(machine, managers)
			result["notified"] += 1
		except Exception:
			frappe.db.rollback(save_point="machine_reminder")
			# One broken record must not stop reminders for all other machines.
			# log_error() stores the traceback in the "Error Log" DocType (Desk > Error Log).
			result["failed"] += 1
			frappe.log_error(
				title=f"Maintenance reminder failed for machine {machine.name}",
				reference_doctype="Machine",
				reference_name=machine.name,
			)
	return result
