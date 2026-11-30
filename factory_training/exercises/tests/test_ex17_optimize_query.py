"""EX17 — Optimise the slow get_machine_overview() (docs/exercises/practice/ex17-optimize-slow-query.md).

The starter implementation in factory_training/exercises/ex17_slow_query.py is CORRECT, so the
correctness tests below pass already. The query-count tests fail until the N+1 queries are gone.

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex17_optimize_query
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import get_datetime

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.tests.utils import unique

MAX_QUERIES = 3


@exercise("EX17")
class TestEX17OptimizeQuery(ExerciseTestCase):
	def overview(self, location=None):
		from factory_training.exercises.ex17_slow_query import get_machine_overview

		return get_machine_overview(location=location)

	def cancel(self, work_order_name):
		with self.set_user(self.manager):
			doc = frappe.get_doc("Maintenance Work Order", work_order_name)
			doc.cancellation_reason = "Wrong machine."
			doc.save()
			apply_workflow(frappe.get_doc("Maintenance Work Order", work_order_name), "Cancel")

	def build_machines(self):
		"""Three machines in a private location:
		busy: 2 completed (900 each) + 1 open; idle: nothing; mixed: 1 completed + 1 cancelled.

		Every call uses a NEW location: the database is rolled back once per test CLASS, so
		machines created by other tests would otherwise show up in this test's overview.
		"""
		self.overview_location = (
			frappe.get_doc({"doctype": "Factory Location", "location_name": unique("Overview Plant ")})
			.insert()
			.name
		)
		busy = self.make_machine(location=self.overview_location).name
		idle = self.make_machine(location=self.overview_location).name
		mixed = self.make_machine(location=self.overview_location).name

		completed = [self.make_completed_work_order(self.make_approved_request(busy)) for _ in range(2)]
		self.make_work_order(self.make_approved_request(busy))
		kept = self.make_completed_work_order(self.make_approved_request(mixed), labor_hours=1)  # 350 + 200
		cancelled = self.make_completed_work_order(self.make_approved_request(mixed))
		self.cancel(cancelled.name)
		return busy, idle, mixed, completed, kept

	# ------------------------------------------------------------------ correctness
	def test_result_is_correct(self):
		busy, idle, mixed, completed, kept = self.build_machines()
		rows = {row["machine"]: row for row in self.overview(self.overview_location)}

		self.assertEqual(set(rows), {busy, idle, mixed})
		self.assertEqual(rows[busy]["open_work_orders"], 1)
		self.assertEqual(rows[busy]["completed_work_orders"], 2)
		self.assertEqual(rows[busy]["total_cost"], 1800)
		latest = max(get_datetime(wo.actual_end_date) for wo in completed)
		self.assertEqual(get_datetime(rows[busy]["last_completed_on"]), latest)

		self.assertEqual(rows[idle]["open_work_orders"], 0)
		self.assertEqual(rows[idle]["completed_work_orders"], 0)
		self.assertEqual(rows[idle]["total_cost"], 0)
		self.assertIsNone(rows[idle]["last_completed_on"])

		self.assertEqual(rows[mixed]["completed_work_orders"], 1)  # the cancelled one is ignored
		self.assertEqual(rows[mixed]["total_cost"], 550)
		self.assertEqual(get_datetime(rows[mixed]["last_completed_on"]), get_datetime(kept.actual_end_date))

	def test_result_shape_and_order(self):
		self.build_machines()
		rows = self.overview(self.overview_location)
		self.assertEqual([r["machine"] for r in rows], sorted(r["machine"] for r in rows))
		for row in rows:
			self.assertEqual(
				set(row),
				{
					"machine",
					"machine_name",
					"open_work_orders",
					"completed_work_orders",
					"total_cost",
					"last_completed_on",
				},
			)
			self.assertEqual(row["machine_name"], "Test Machine")

	def test_without_location_all_machines_are_returned(self):
		busy, idle, mixed, *_ = self.build_machines()
		machines = {row["machine"] for row in self.overview()}
		self.assertTrue({busy, idle, mixed} <= machines)

	# ------------------------------------------------------------------ performance
	def test_query_count_is_small(self):
		self.build_machines()
		self.overview(self.overview_location)  # warm up metadata caches
		with self.assertQueryCount(MAX_QUERIES):
			self.overview(self.overview_location)

	def test_query_count_does_not_grow_with_the_number_of_machines(self):
		self.build_machines()
		for _ in range(5):
			self.make_machine(location=self.overview_location)
		self.overview(self.overview_location)  # warm up
		with self.assertQueryCount(MAX_QUERIES):
			rows = self.overview(self.overview_location)
		self.assertEqual(len(rows), 8)
