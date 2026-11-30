"""Background jobs, scheduler events and doc_events hooks.

How to test code that normally runs in a worker:

* call the job function directly (it is a plain Python function), and
* replace ``frappe.enqueue`` with a mock to check *what would be queued*, without Redis.
"""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, today

from factory_training.maintenance_management.constants import MACHINE, MachineStatus
from factory_training.maintenance_management.jobs import maintenance_reminders
from factory_training.maintenance_management.queries.maintenance_queries import (
	get_machines_due_for_maintenance,
)
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


class TestMaintenanceReminders(MaintenanceTestCase):
	def test_due_machine_query_includes_overdue_and_upcoming_only(self):
		overdue = self.make_machine(next_maintenance_date=add_days(today(), -1)).name
		soon = self.make_machine(next_maintenance_date=add_days(today(), 3)).name
		later = self.make_machine(next_maintenance_date=add_days(today(), 30)).name
		retired = self.make_machine(next_maintenance_date=today(), status=MachineStatus.RETIRED).name

		due = {m.name for m in get_machines_due_for_maintenance(days_ahead=7)}
		self.assertTrue({overdue, soon} <= due)
		self.assertNotIn(later, due)
		self.assertNotIn(retired, due)

	def test_scheduler_entry_queues_one_deduplicated_job(self):
		self.make_machine(next_maintenance_date=add_days(today(), 2))
		with patch("frappe.enqueue") as enqueue:
			maintenance_reminders.send_upcoming_maintenance_reminders()

		enqueue.assert_called_once()
		kwargs = enqueue.call_args.kwargs
		self.assertEqual(kwargs["queue"], "long")
		self.assertTrue(kwargs["deduplicate"])
		self.assertIn(today(), kwargs["job_id"])
		self.assertTrue(kwargs["machine_names"])

	def test_scheduler_does_nothing_when_disabled(self):
		self.make_machine(next_maintenance_date=today())
		settings = frappe.get_single("Maintenance Settings")
		settings.enable_maintenance_reminders = 0
		settings.save()
		try:
			with patch("frappe.enqueue") as enqueue:
				maintenance_reminders.send_upcoming_maintenance_reminders()
			enqueue.assert_not_called()
		finally:
			settings.enable_maintenance_reminders = 1
			settings.save()

	def test_job_creates_one_notification_per_manager_and_deduplicates(self):
		machine = self.make_machine(next_maintenance_date=add_days(today(), 1)).name

		result = maintenance_reminders.create_maintenance_reminders([machine])
		self.assertEqual(result["failed"], 0)
		filters = {"document_type": MACHINE, "document_name": machine, "for_user": self.manager}
		self.assertEqual(frappe.db.count("Notification Log", filters), 1)

		# Running the daily job again must not create a second identical reminder.
		maintenance_reminders.create_maintenance_reminders([machine])
		self.assertEqual(frappe.db.count("Notification Log", filters), 1)

	def test_one_failing_machine_is_logged_and_does_not_stop_the_others(self):
		good = self.make_machine(next_maintenance_date=today()).name
		bad = self.make_machine(next_maintenance_date=today()).name
		real_notify = maintenance_reminders.notify_machine_due

		def flaky_notify(machine, managers):
			if machine["name"] == bad:
				raise RuntimeError("simulated failure")
			return real_notify(machine, managers)

		errors_before = frappe.db.count("Error Log")
		with patch.object(maintenance_reminders, "notify_machine_due", side_effect=flaky_notify):
			result = maintenance_reminders.create_maintenance_reminders([good, bad])

		self.assertEqual(result, {"notified": 1, "failed": 1})
		self.assertEqual(frappe.db.count("Error Log"), errors_before + 1)
		self.assertTrue(frappe.db.exists("Notification Log", {"document_name": good}))
		self.assertFalse(frappe.db.exists("Notification Log", {"document_name": bad}))


class TestEnqueueAfterCommit(MaintenanceTestCase):
	def test_approval_queues_the_notification_after_commit(self):
		request = self.make_request()
		with patch("frappe.enqueue") as enqueue, self.set_user(self.manager):
			from factory_training.maintenance_management.services import maintenance_service

			maintenance_service.approve_maintenance_request(request.name)

		calls = [c for c in enqueue.call_args_list if "notify_request_decision" in c.args[0]]
		self.assertEqual(len(calls), 1)
		self.assertTrue(calls[0].kwargs["enqueue_after_commit"])
		self.assertEqual(calls[0].kwargs["request_name"], request.name)

	def test_release_queues_the_technician_notification(self):
		with patch("frappe.enqueue") as enqueue:
			work_order = self.make_work_order()
		calls = [c for c in enqueue.call_args_list if "notify_technician_assignment" in c.args[0]]
		self.assertEqual(len(calls), 1)
		self.assertEqual(calls[0].kwargs["work_order_name"], work_order.name)
		self.assertEqual(calls[0].kwargs["assigned_by"], self.manager)


class TestUserDocEvent(MaintenanceTestCase):
	def test_disabling_a_technician_with_open_work_queues_a_manager_notification(self):
		technician = frappe.get_doc("User", self.other_technician)
		work_order = self.make_work_order(technician=technician.name)

		with patch("frappe.enqueue") as enqueue:
			technician.enabled = 0
			technician.save(ignore_permissions=True)

		calls = [
			c for c in enqueue.call_args_list if "notify_managers_about_disabled_technician" in str(c.args)
		]
		self.assertEqual(len(calls), 1)
		self.assertEqual(calls[0].kwargs["work_orders"], [work_order.name])

	def test_disabling_a_user_without_open_work_queues_nothing(self):
		user = frappe.get_doc("User", self.auditor)
		with patch("frappe.enqueue") as enqueue:
			user.enabled = 0
			user.save(ignore_permissions=True)
		calls = [
			c for c in enqueue.call_args_list if "notify_managers_about_disabled_technician" in str(c.args)
		]
		self.assertEqual(calls, [])
