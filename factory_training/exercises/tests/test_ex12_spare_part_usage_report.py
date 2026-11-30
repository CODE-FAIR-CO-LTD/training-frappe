"""EX12 — Script Report "Spare Part Usage" (docs/exercises/practice/ex12-spare-part-usage-report.md).

Run (after `bench migrate`, so the new report exists in the database):

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report
"""

import frappe
from frappe.desk.query_report import run as run_report
from frappe.utils import add_days, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise

REPORT = "Spare Part Usage"


def rows_by_part(result):
	return {
		row["spare_part"]: row for row in result["result"] if isinstance(row, dict) and row.get("spare_part")
	}


@exercise("EX12")
class TestEX12SparePartUsageReport(ExerciseTestCase):
	# The database is rolled back once per test CLASS, not per test. Tests that assert exact
	# totals or the absence of a part therefore create their OWN spare parts — otherwise work
	# orders completed by other tests in this class would change the numbers (order-dependent).

	def run_as_manager(self, **filters):
		filters.setdefault("from_date", add_days(today(), -1))
		filters.setdefault("to_date", today())
		with self.set_user(self.manager):
			return run_report(REPORT, filters=filters)

	def test_report_is_a_standard_script_report(self):
		report = frappe.get_doc("Report", REPORT)
		self.assertEqual(report.report_type, "Script Report")
		self.assertEqual(report.ref_doctype, "Maintenance Work Order")
		self.assertEqual(report.is_standard, "Yes")
		self.assertEqual(report.module, "Maintenance Management")

	def test_columns_use_the_documented_fieldnames(self):
		result = self.run_as_manager()
		fieldnames = [c["fieldname"] if isinstance(c, dict) else c for c in result["columns"]]
		for expected in (
			"spare_part",
			"part_name",
			"unit_of_measure",
			"total_quantity",
			"total_amount",
			"work_orders",
		):
			self.assertIn(expected, fieldnames)

	def test_usage_is_aggregated_per_part_over_completed_work_orders(self):
		bearing = self.make_spare_part(standard_cost=100)
		belt = self.make_spare_part(standard_cost=250.5)
		# Two completed work orders use the bearing (2 + 3 pcs at 100), one uses the belt.
		self.make_completed_work_order(parts=[{"spare_part": bearing, "quantity": 2}])
		self.make_completed_work_order(
			parts=[{"spare_part": bearing, "quantity": 3}, {"spare_part": belt, "quantity": 1}]
		)

		rows = rows_by_part(self.run_as_manager())
		self.assertEqual(rows[bearing]["total_quantity"], 5)
		self.assertEqual(rows[bearing]["total_amount"], 500)
		self.assertEqual(rows[bearing]["work_orders"], 2)
		self.assertEqual(rows[belt]["total_quantity"], 1)
		self.assertEqual(rows[belt]["total_amount"], 250.5)
		self.assertEqual(rows[belt]["work_orders"], 1)
		self.assertEqual(rows[bearing]["part_name"], "Test Part")
		self.assertEqual(rows[bearing]["unit_of_measure"], "Pcs")

	def test_parts_of_unfinished_work_orders_are_not_counted(self):
		unfinished_part = self.make_spare_part(standard_cost=10)
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			doc = frappe.get_doc("Maintenance Work Order", work_order.name)
			doc.append("parts", {"spare_part": unfinished_part, "quantity": 7})
			doc.save()  # still In Progress (docstatus 0)

		self.assertNotIn(unfinished_part, rows_by_part(self.run_as_manager()))

	def test_rows_are_sorted_by_total_amount_descending(self):
		cheap_part = self.make_spare_part(standard_cost=10)
		self.make_completed_work_order(
			parts=[{"spare_part": cheap_part, "quantity": 1}, {"spare_part": self.belt, "quantity": 4}]
		)
		rows = self.run_as_manager()["result"]
		# Ignore a "Total" row if you enabled add_total_row.
		amounts = [
			row["total_amount"]
			for row in rows
			if isinstance(row, dict) and frappe.db.exists("Spare Part", row.get("spare_part"))
		]
		self.assertGreaterEqual(len(amounts), 2)
		self.assertEqual(amounts, sorted(amounts, reverse=True))

	def test_spare_part_filter(self):
		self.make_completed_work_order(
			parts=[{"spare_part": self.bearing, "quantity": 1}, {"spare_part": self.belt, "quantity": 1}]
		)
		rows = rows_by_part(self.run_as_manager(spare_part=self.belt))
		self.assertEqual(set(rows), {self.belt})

	def test_date_filter_uses_the_completion_date(self):
		dated_part = self.make_spare_part(standard_cost=10)
		self.make_completed_work_order(parts=[{"spare_part": dated_part, "quantity": 1}])
		old = self.run_as_manager(from_date=add_days(today(), -30), to_date=add_days(today(), -10))
		self.assertNotIn(dated_part, rows_by_part(old))
		# The whole "to_date" day must be included (Datetime column).
		self.assertIn(dated_part, rows_by_part(self.run_as_manager(from_date=today(), to_date=today())))

	def test_chart_is_returned(self):
		self.make_completed_work_order()
		result = self.run_as_manager()
		self.assertTrue(result.get("chart"))
		self.assertEqual(result["chart"]["type"], "bar")

	def test_report_is_not_available_to_technicians(self):
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			run_report(REPORT, filters={"from_date": today(), "to_date": today()})
