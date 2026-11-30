"""EX14 — Prevent overlapping work orders for one machine
(docs/exercises/practice/ex14-prevent-overlapping-work-orders.md).

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex14_overlapping_work_orders
"""

import frappe
from frappe.utils import add_days, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.services import maintenance_service as service


def day(offset: int) -> str:
	return add_days(today(), offset)


@exercise("EX14")
class TestEX14OverlappingWorkOrders(ExerciseTestCase):
	def overlap_error(self):
		from factory_training.maintenance_management.exceptions import OverlappingWorkOrderError

		return OverlappingWorkOrderError

	def plan(self, machine, start, end, **values):
		return self.make_preventive_work_order(
			machine, planned_start_date=day(start), planned_end_date=day(end), **values
		)

	def test_exception_class_is_a_conflict(self):
		error = self.overlap_error()
		self.assertTrue(issubclass(error, frappe.ValidationError))
		self.assertEqual(error.http_status_code, 409)

	def test_overlapping_range_is_rejected(self):
		machine = self.make_machine().name
		self.plan(machine, 10, 12)
		with self.assertRaises(self.overlap_error()):
			self.plan(machine, 11, 13)

	def test_range_inside_another_range_is_rejected(self):
		machine = self.make_machine().name
		self.plan(machine, 10, 20)
		with self.assertRaises(self.overlap_error()):
			self.plan(machine, 12, 13)

	def test_touching_on_the_same_day_counts_as_overlap(self):
		machine = self.make_machine().name
		self.plan(machine, 10, 12)
		with self.assertRaises(self.overlap_error()):
			self.plan(machine, 12, 14)  # both use day 12

	def test_next_day_is_allowed(self):
		machine = self.make_machine().name
		self.plan(machine, 10, 12)
		self.assertTrue(self.plan(machine, 13, 14).name)

	def test_other_machines_are_not_affected(self):
		self.plan(self.make_machine().name, 10, 12)
		self.assertTrue(self.plan(self.make_machine().name, 10, 12).name)

	def test_work_orders_without_planned_dates_do_not_block(self):
		machine = self.make_machine().name
		self.make_preventive_work_order(machine)  # no dates
		self.assertTrue(self.plan(machine, 10, 12).name)
		self.assertTrue(self.make_preventive_work_order(machine).name)

	def test_saving_the_same_work_order_again_is_allowed(self):
		machine = self.make_machine().name
		work_order = self.plan(machine, 10, 12)
		with self.set_user(self.manager):
			work_order.reload()
			work_order.work_description = "Changed description"
			work_order.save()

	def test_moving_dates_into_another_range_is_rejected(self):
		machine = self.make_machine().name
		self.plan(machine, 10, 12)
		other = self.plan(machine, 20, 22)
		with self.set_user(self.manager):
			other.reload()
			other.planned_start_date = day(11)
			other.planned_end_date = day(12)
			with self.assertRaises(self.overlap_error()):
				other.save()

	def test_completed_work_orders_do_not_block(self):
		machine = self.make_machine().name
		request = self.make_approved_request(machine)
		with self.set_user(self.manager):
			work_order, _ = service.create_work_order(
				maintenance_request=request.name,
				assigned_technician=self.technician,
				planned_start_date=day(-2),
				planned_end_date=day(5),
			)
		with self.set_user(self.technician):
			service.start_maintenance(work_order.name)
			service.complete_maintenance(work_order.name, findings="Done", solution="Fixed", labor_hours=1)

		self.assertTrue(self.plan(machine, 1, 3).name)

	def test_error_message_names_the_conflicting_work_order(self):
		machine = self.make_machine().name
		first = self.plan(machine, 10, 12)
		try:
			self.plan(machine, 11, 11)
		except self.overlap_error() as e:
			self.assertIn(first.name, str(e))
		else:
			self.fail("OverlappingWorkOrderError not raised")
