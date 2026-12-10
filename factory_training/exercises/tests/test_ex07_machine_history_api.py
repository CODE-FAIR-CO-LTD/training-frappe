"""EX07 — GET API machine history (docs/exercises/practice/ex07-machine-history-api.md).

Contract
    ``factory_training.api.machine.get_machine_history(machine, start=0, page_length=20)``
    * whitelisted, HTTP GET only
    * returns {"machine", "machine_name", "start", "page_length", "has_more", "work_orders": [...]}
    * work_orders: only Completed and Cancelled work orders (docstatus 1 and 2) of the machine,
      newest ``actual_end_date`` first; each item has at least name, status, maintenance_type,
      technician_name, actual_end_date, total_cost and parts (list of spare_part, part_name,
      quantity, amount)
    * pagination with start / page_length; has_more tells whether another page exists
    * page_length must be 1..100 and start >= 0 -> frappe.ValidationError
    * unknown machine -> frappe.DoesNotExistError
"""

import frappe
from frappe.utils import add_to_date, now_datetime

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.services import maintenance_service as service

API_PATH = "factory_training.api.machine.get_machine_history"


@exercise("EX07")
class TestEX07MachineHistoryAPI(ExerciseTestCase):
	def api(self):
		return frappe.get_attr(API_PATH)

	def complete_work_order(self, machine, hours_ago):
		"""A completed work order whose work ended `hours_ago` hours ago."""
		work_order = self.make_work_order(self.make_approved_request(machine))
		now = now_datetime()
		with self.set_user(self.technician):
			service.start_maintenance(
				work_order.name, actual_start_date=add_to_date(now, hours=-(hours_ago + 1))
			)
			service.complete_maintenance(
				work_order.name,
				findings="Worn part.",
				solution="Replaced it.",
				labor_hours=1,
				actual_end_date=add_to_date(now, hours=-hours_ago),
				parts=[{"spare_part": self.bearing, "quantity": 2}],
			)
		return work_order.name

	def call(self, **kwargs):
		with self.set_user(self.manager):
			return self.api()(**kwargs)

	def test_is_a_get_endpoint(self):
		fn = self.api()
		self.assertIn(fn, frappe.whitelisted)
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[fn], ("GET", "QUERY"))

	def test_machine_without_history(self):
		machine = self.make_machine()
		result = self.call(machine=machine.name)
		self.assertEqual(result["machine"], machine.name)
		self.assertEqual(result["machine_name"], machine.machine_name)
		self.assertEqual(result["work_orders"], [])
		self.assertFalse(result["has_more"])

	def test_lists_completed_work_orders_with_parts(self):
		machine = self.make_machine().name
		done = self.complete_work_order(machine, hours_ago=5)
		open_request = self.make_approved_request(machine)
		still_open = self.make_work_order(open_request)

		rows = self.call(machine=machine)["work_orders"]
		names = [row["name"] for row in rows]
		self.assertEqual(names, [done])
		self.assertNotIn(still_open.name, names)

		row = rows[0]
		for key in ("status", "maintenance_type", "technician_name", "actual_end_date", "total_cost"):
			self.assertIn(key, row)
		self.assertEqual(row["status"], "Completed")
		self.assertEqual(row["total_cost"], 350 + 200)  # 1 h x 350 + 2 x 100
		self.assertEqual(len(row["parts"]), 1)
		self.assertEqual(row["parts"][0]["spare_part"], self.bearing)
		self.assertEqual(row["parts"][0]["quantity"], 2)
		self.assertEqual(row["parts"][0]["amount"], 200)

	def test_newest_work_is_first(self):
		machine = self.make_machine().name
		oldest = self.complete_work_order(machine, hours_ago=30)
		newest = self.complete_work_order(machine, hours_ago=2)
		middle = self.complete_work_order(machine, hours_ago=10)

		names = [row["name"] for row in self.call(machine=machine)["work_orders"]]
		self.assertEqual(names, [newest, middle, oldest])

	def test_pagination(self):
		machine = self.make_machine().name
		expected = [self.complete_work_order(machine, hours_ago=h) for h in (1, 2, 3)]

		first = self.call(machine=machine, start=0, page_length=2)
		self.assertEqual([r["name"] for r in first["work_orders"]], expected[:2])
		self.assertTrue(first["has_more"])
		self.assertEqual((first["start"], first["page_length"]), (0, 2))

		second = self.call(machine=machine, start=2, page_length=2)
		self.assertEqual([r["name"] for r in second["work_orders"]], expected[2:])
		self.assertFalse(second["has_more"])

	def test_invalid_paging_parameters_are_rejected(self):
		machine = self.make_machine().name
		for kwargs in ({"page_length": 0}, {"page_length": 101}, {"start": -1}):
			with self.subTest(**kwargs), self.assertRaises(frappe.ValidationError):
				self.call(machine=machine, **kwargs)

	def test_unknown_machine(self):
		with self.assertRaises(frappe.DoesNotExistError):
			self.call(machine="NO-SUCH-MACHINE")
