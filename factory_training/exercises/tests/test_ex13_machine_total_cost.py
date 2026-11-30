"""EX13 — Machine.total_maintenance_cost updated by a background job
(docs/exercises/practice/ex13-machine-total-cost-background-job.md).

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex13_machine_total_cost
"""

from unittest.mock import patch

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import get_datetime

from factory_training.exercises.tests.base import ExerciseTestCase, exercise

JOB = "factory_training.maintenance_management.jobs.machine_costs.update_machine_total_cost"


def method_path(call) -> str:
	method = call.args[0] if call.args else call.kwargs.get("method")
	if isinstance(method, str):
		return method
	return f"{method.__module__}.{method.__qualname__}"


def job_calls(enqueue_mock):
	return [c for c in enqueue_mock.call_args_list if method_path(c) == JOB]


@exercise("EX13")
class TestEX13MachineTotalCost(ExerciseTestCase):
	def cancel(self, work_order_name):
		with self.set_user(self.manager):
			doc = frappe.get_doc("Maintenance Work Order", work_order_name)
			doc.cancellation_reason = "Booked on the wrong machine."
			doc.save()
			apply_workflow(frappe.get_doc("Maintenance Work Order", work_order_name), "Cancel")

	def test_machine_has_a_read_only_currency_field(self):
		field = frappe.get_meta("Machine").get_field("total_maintenance_cost")
		self.assertIsNotNone(field, "Add the field total_maintenance_cost to Machine")
		self.assertEqual(field.fieldtype, "Currency")
		self.assertTrue(field.read_only)

	def test_completing_a_work_order_queues_the_job_after_commit(self):
		machine = self.make_machine().name
		with patch("frappe.enqueue") as enqueue:
			self.make_completed_work_order(self.make_approved_request(machine))

		calls = job_calls(enqueue)
		self.assertEqual(len(calls), 1, "Queue the job exactly once, in on_submit")
		self.assertTrue(calls[0].kwargs.get("enqueue_after_commit"))
		self.assertEqual(calls[0].kwargs.get("machine"), machine)

	def test_cancelling_a_work_order_queues_the_job_after_commit(self):
		machine = self.make_machine().name
		work_order = self.make_completed_work_order(self.make_approved_request(machine))
		with patch("frappe.enqueue") as enqueue:
			self.cancel(work_order.name)

		calls = job_calls(enqueue)
		self.assertEqual(len(calls), 1, "Queue the job exactly once, in on_cancel")
		self.assertTrue(calls[0].kwargs.get("enqueue_after_commit"))
		self.assertEqual(calls[0].kwargs.get("machine"), machine)

	def test_saving_a_draft_does_not_queue_the_job(self):
		with patch("frappe.enqueue") as enqueue:
			self.make_work_order(assign=False)  # Draft only
		self.assertEqual(job_calls(enqueue), [])

	def test_job_sums_completed_work_orders_only(self):
		from factory_training.maintenance_management.jobs.machine_costs import update_machine_total_cost

		machine = self.make_machine().name
		# 2 h x 350 + 2 x 100 = 900
		self.make_completed_work_order(self.make_approved_request(machine))
		# 1 h x 350 + 2 x 250.5 = 851
		second = self.make_completed_work_order(
			self.make_approved_request(machine),
			labor_hours=1,
			parts=[{"spare_part": self.belt, "quantity": 2}],
		)
		# An open work order must not count.
		self.make_work_order(self.make_approved_request(machine))

		update_machine_total_cost(machine)
		self.assertEqual(frappe.db.get_value("Machine", machine, "total_maintenance_cost"), 1751)

		self.cancel(second.name)
		update_machine_total_cost(machine)
		self.assertEqual(frappe.db.get_value("Machine", machine, "total_maintenance_cost"), 900)

	def test_job_is_idempotent_and_does_not_touch_modified(self):
		from factory_training.maintenance_management.jobs.machine_costs import update_machine_total_cost

		machine = self.make_machine().name
		self.make_completed_work_order(self.make_approved_request(machine))
		modified_before = get_datetime(frappe.db.get_value("Machine", machine, "modified"))

		update_machine_total_cost(machine)
		update_machine_total_cost(machine)

		self.assertEqual(frappe.db.get_value("Machine", machine, "total_maintenance_cost"), 900)
		# A statistic is not a user edit: keep `modified`, so a user who has the Machine form
		# open does not get "Document has been modified after you have opened it".
		self.assertEqual(get_datetime(frappe.db.get_value("Machine", machine, "modified")), modified_before)

	def test_machine_without_work_orders_gets_zero(self):
		from factory_training.maintenance_management.jobs.machine_costs import update_machine_total_cost

		machine = self.make_machine().name
		update_machine_total_cost(machine)
		self.assertEqual(frappe.db.get_value("Machine", machine, "total_maintenance_cost"), 0)

	def test_job_ignores_a_machine_that_was_deleted_meanwhile(self):
		from factory_training.maintenance_management.jobs.machine_costs import update_machine_total_cost

		# Jobs run later than the request that queued them; the record may be gone.
		update_machine_total_cost("MACHINE-THAT-DOES-NOT-EXIST")
