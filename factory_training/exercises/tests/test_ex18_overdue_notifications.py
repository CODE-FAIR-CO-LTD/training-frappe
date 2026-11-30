"""EX18 — Weekly overdue work order notifications
(docs/exercises/practice/ex18-overdue-work-order-notifications.md).

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex18_overdue_notifications
"""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.services import maintenance_service as service

MODULE = "factory_training.maintenance_management.jobs.overdue_work_orders"
ENTRY_POINT = f"{MODULE}.send_overdue_work_order_notifications"


@exercise("EX18")
class TestEX18OverdueNotifications(ExerciseTestCase):
	def job(self):
		return frappe.get_module(MODULE)

	def make_released(self, planned_end_offset: int, *, technician=None):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			work_order, _ = service.create_work_order(
				maintenance_request=request.name,
				assigned_technician=technician or self.technician,
				planned_start_date=add_days(today(), planned_end_offset - 2),
				planned_end_date=add_days(today(), planned_end_offset),
			)
		return work_order

	def notification_count(self, work_order, user):
		return frappe.db.count(
			"Notification Log",
			{"document_type": "Maintenance Work Order", "document_name": work_order, "for_user": user},
		)

	def test_entry_point_is_scheduled_weekly(self):
		weekly = frappe.get_hooks("scheduler_events").get("weekly", [])
		self.assertIn(ENTRY_POINT, weekly)

	def test_overdue_query(self):
		overdue = self.make_released(-1)  # planned end was yesterday, still Open
		in_progress = self.make_released(-3)
		with self.set_user(self.technician):
			service.start_maintenance(in_progress.name)
		not_due = self.make_released(1)  # planned end tomorrow
		draft = self.make_work_order(assign=False)  # Draft is not released yet
		with self.set_user(self.manager):
			frappe.db.set_value(
				"Maintenance Work Order", draft.name, "planned_end_date", add_days(today(), -5)
			)
		completed = self.make_released(-2)
		with self.set_user(self.technician):
			service.start_maintenance(completed.name)
			service.complete_maintenance(completed.name, findings="a", solution="b", labor_hours=1)

		names = [row["name"] for row in self.job().get_overdue_work_orders()]
		self.assertIn(overdue.name, names)
		self.assertIn(in_progress.name, names)
		for excluded in (not_due.name, draft.name, completed.name):
			self.assertNotIn(excluded, names)

	def test_entry_point_queues_one_deduplicated_long_job(self):
		overdue = self.make_released(-1)
		with patch("frappe.enqueue") as enqueue:
			self.job().send_overdue_work_order_notifications()

		enqueue.assert_called_once()
		kwargs = enqueue.call_args.kwargs
		self.assertEqual(kwargs["queue"], "long")
		self.assertTrue(kwargs["deduplicate"])
		self.assertIn(today(), kwargs["job_id"])
		self.assertIn(overdue.name, kwargs["work_order_names"])

	def test_entry_point_does_nothing_without_overdue_work(self):
		with (
			patch(f"{MODULE}.get_overdue_work_orders", return_value=[]),
			patch("frappe.enqueue") as enqueue,
		):
			self.job().send_overdue_work_order_notifications()
		enqueue.assert_not_called()

	def test_managers_and_the_technician_are_notified_once(self):
		overdue = self.make_released(-1)
		result = self.job().create_overdue_notifications([overdue.name])
		self.assertEqual(result, {"notified": 1, "failed": 0})

		for user in (self.manager, self.other_manager, self.technician):
			self.assertEqual(self.notification_count(overdue.name, user), 1, user)
		self.assertEqual(self.notification_count(overdue.name, self.other_technician), 0)

		# Next week the job runs again: no duplicate notification for the same overdue date.
		self.job().create_overdue_notifications([overdue.name])
		for user in (self.manager, self.technician):
			self.assertEqual(self.notification_count(overdue.name, user), 1, user)

	def test_one_failing_work_order_is_logged_and_the_rest_continue(self):
		good = self.make_released(-1)
		bad = self.make_released(-2)
		module = self.job()
		real_notify = module.notify_overdue_work_order

		def flaky(work_order, managers):
			if work_order["name"] == bad.name:
				raise RuntimeError("simulated failure")
			return real_notify(work_order, managers)

		errors_before = frappe.db.count("Error Log")
		with patch(f"{MODULE}.notify_overdue_work_order", side_effect=flaky):
			result = module.create_overdue_notifications([good.name, bad.name])

		self.assertEqual(result, {"notified": 1, "failed": 1})
		self.assertEqual(frappe.db.count("Error Log"), errors_before + 1)
		self.assertEqual(self.notification_count(good.name, self.manager), 1)
		self.assertEqual(self.notification_count(bad.name, self.manager), 0)
