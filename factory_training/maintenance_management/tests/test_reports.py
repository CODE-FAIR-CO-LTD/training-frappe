"""Report tests.

Reports are executed through ``frappe.desk.query_report.run`` — the same function the Desk
report view calls — so the report's role list and the ref DocType permission are checked too.
"""

import frappe
from frappe.desk.query_report import run as run_report
from frappe.utils import add_days, today

from factory_training.maintenance_management.constants import Role
from factory_training.maintenance_management.queries.maintenance_queries import get_machine_history
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase, make_user


def rows_by(result, key):
	return {row[key]: row for row in result["result"] if isinstance(row, dict) and row.get(key)}


class TestReports(MaintenanceTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.machine = cls.make_machine().name

	def setUp(self):
		frappe.set_user("Administrator")

	def test_request_summary_query_report(self):
		self.make_request(self.machine)
		self.make_approved_request(self.make_machine().name)

		with self.set_user(self.manager):
			result = run_report(
				"Maintenance Request Summary",
				filters={"from_date": add_days(today(), -1), "to_date": today()},
			)
		# Column labels such as "Total Requests:Int:120" become fieldnames ("total_requests").
		row = rows_by(result, "machine")[self.machine]
		self.assertEqual(row["total_requests"], 1)
		self.assertEqual(row["open"], 1)
		self.assertEqual(row["high_or_urgent"], 0)

	def test_query_report_is_not_available_to_technicians(self):
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			run_report("Maintenance Request Summary", filters={"from_date": today(), "to_date": today()})

	def test_work_order_status_report_respects_row_level_permissions(self):
		mine = self.make_work_order()
		theirs = self.make_work_order(technician=self.other_technician)

		with self.set_user(self.technician):
			result = run_report(
				"Work Order Status Report", filters={"from_date": today(), "to_date": today()}
			)
		names = set(rows_by(result, "name"))
		self.assertIn(mine.name, names)
		self.assertNotIn(theirs.name, names)
		self.assertTrue(result["chart"])
		self.assertTrue(result["report_summary"])

	def test_cost_by_machine_aggregates_completed_work(self):
		machine = self.make_machine().name
		self.make_completed_work_order(self.make_approved_request(machine), labor_hours=2)  # 700 + 200

		with self.set_user(self.manager):
			result = run_report(
				"Maintenance Cost by Machine", filters={"from_date": today(), "to_date": today()}
			)
		row = rows_by(result, "machine")[machine]
		self.assertEqual(row["work_orders"], 1)
		self.assertEqual(row["labor_cost"], 700)
		self.assertEqual(row["parts_cost"], 200)
		self.assertEqual(row["total_cost"], 900)

	def test_machine_history_lists_parts_used(self):
		machine = self.make_machine().name
		work_order = self.make_completed_work_order(self.make_approved_request(machine))

		with self.set_user(self.manager):
			result = run_report("Machine Maintenance History", filters={"machine": machine})
		row = rows_by(result, "name")[work_order.name]
		self.assertIn(self.bearing, row["parts_used"])
		self.assertIn("1 completed work orders", result["message"])

	def test_technician_workload_counts_statuses(self):
		technician = make_user(Role.TECHNICIAN, "workload")
		self.make_work_order(technician=technician)  # Open
		started = self.make_work_order(technician=technician)
		with self.set_user(technician):
			service.start_maintenance(started.name)  # In Progress

		with self.set_user(self.manager):
			result = run_report(
				"Technician Workload Report", filters={"from_date": today(), "to_date": today()}
			)
		row = rows_by(result, "assigned_technician")[technician]
		self.assertEqual(row["open"], 1)
		self.assertEqual(row["in_progress"], 1)
		self.assertEqual(row["total"], 2)


class TestQueryPerformance(MaintenanceTestCase):
	def test_machine_history_does_not_run_one_query_per_work_order(self):
		"""N+1 check: the number of queries must not grow with the number of work orders."""
		machine = self.make_machine().name
		for _ in range(3):
			self.make_completed_work_order(self.make_approved_request(machine))

		with self.set_user(self.manager), self.assertQueryCount(4):
			history = get_machine_history(machine)
		self.assertEqual(len(history), 3)
		self.assertTrue(all(wo["parts"] for wo in history))
