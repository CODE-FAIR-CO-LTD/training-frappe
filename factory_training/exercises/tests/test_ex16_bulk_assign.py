"""EX16 — Bulk assign with per-item savepoints (docs/exercises/practice/ex16-bulk-assign-with-savepoints.md).

bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex16_bulk_assign
"""

import json
from unittest.mock import patch

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import WorkOrderStatus
from factory_training.maintenance_management.services import maintenance_service

SERVICE_PATH = "factory_training.maintenance_management.services.maintenance_service"


@exercise("EX16")
class TestEX16BulkAssign(ExerciseTestCase):
	def service(self):
		from factory_training.maintenance_management.services.maintenance_service import (
			bulk_assign_technician,
		)

		return bulk_assign_technician

	def api(self):
		from factory_training.api.maintenance_work_order import bulk_assign_technician

		return bulk_assign_technician

	def drafts(self, count):
		return [self.make_work_order(assign=False).name for _ in range(count)]

	def test_api_is_post_only(self):
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[self.api()], ["POST"])

	def test_all_items_succeed(self):
		names = self.drafts(3)
		with self.set_user(self.manager):
			response = self.api()(work_orders=names, technician=self.technician)

		self.assertEqual(response["succeeded"], 3)
		self.assertEqual(response["failed"], 0)
		self.assertEqual([r["work_order"] for r in response["results"]], names)
		for name in names:
			saved = frappe.db.get_value(
				"Maintenance Work Order", name, ["status", "assigned_technician"], as_dict=True
			)
			self.assertEqual(
				(saved.status, saved.assigned_technician), (WorkOrderStatus.OPEN, self.technician)
			)

	def test_one_failing_item_does_not_stop_the_others(self):
		draft = self.drafts(1)[0]
		in_progress = self.make_started_work_order().name  # cannot be (re)assigned here
		with self.set_user(self.manager):
			results = self.service()([draft, in_progress, "MWO-DOES-NOT-EXIST"], self.technician)

		by_name = {r["work_order"]: r for r in results}
		self.assertTrue(by_name[draft]["ok"])
		self.assertEqual(by_name[draft]["status"], WorkOrderStatus.OPEN)
		self.assertIsNone(by_name[draft]["error"])
		for failed in (in_progress, "MWO-DOES-NOT-EXIST"):
			self.assertFalse(by_name[failed]["ok"])
			self.assertTrue(by_name[failed]["error"])
		self.assertEqual(
			frappe.db.get_value("Maintenance Work Order", in_progress, "status"), WorkOrderStatus.IN_PROGRESS
		)

	def test_failed_item_is_rolled_back_completely(self):
		"""assign = save technician, then release. If the release fails, the saved technician of
		THAT item must be undone (savepoint), while the other items stay assigned."""
		first, second = self.drafts(2)
		real_apply_workflow = maintenance_service.apply_workflow

		def fail_for_second(doc, action):
			if doc.name == second:
				frappe.throw("Simulated failure while releasing")
			return real_apply_workflow(doc, action)

		with (
			self.set_user(self.manager),
			patch(f"{SERVICE_PATH}.apply_workflow", side_effect=fail_for_second),
		):
			results = self.service()([first, second], self.technician)

		self.assertEqual([r["ok"] for r in results], [True, False])
		self.assertEqual(
			frappe.db.get_value("Maintenance Work Order", first, "assigned_technician"), self.technician
		)
		saved = frappe.db.get_value(
			"Maintenance Work Order", second, ["status", "assigned_technician"], as_dict=True
		)
		self.assertEqual(saved.status, WorkOrderStatus.DRAFT)
		self.assertIsNone(saved.assigned_technician)

	def test_caught_errors_do_not_leave_messages_for_the_browser(self):
		in_progress = self.make_started_work_order().name
		frappe.local.message_log = []
		with self.set_user(self.manager):
			self.service()([in_progress], self.technician)
		self.assertEqual(frappe.local.message_log, [])

	def test_duplicates_are_processed_once(self):
		name = self.drafts(1)[0]
		with self.set_user(self.manager):
			results = self.service()([name, name, name], self.technician)
		self.assertEqual(len(results), 1)

	def test_accepts_a_json_string(self):
		names = self.drafts(2)
		with self.set_user(self.manager):
			response = self.api()(work_orders=json.dumps(names), technician=self.technician)
		self.assertEqual(response["succeeded"], 2)

	def test_empty_and_too_long_lists_are_rejected(self):
		with self.set_user(self.manager):
			with self.assertRaises(frappe.ValidationError):
				self.service()([], self.technician)
			with self.assertRaises(frappe.ValidationError):
				self.service()([f"MWO-FAKE-{i}" for i in range(51)], self.technician)

	def test_technicians_cannot_bulk_assign(self):
		names = self.drafts(1)
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			self.service()(names, self.technician)

	def test_invalid_technician_fails_every_item_without_changes(self):
		names = self.drafts(2)
		with self.set_user(self.manager):
			results = self.service()(names, self.operator)  # not a technician
		self.assertTrue(all(not r["ok"] for r in results))
		for name in names:
			self.assertIsNone(frappe.db.get_value("Maintenance Work Order", name, "assigned_technician"))
