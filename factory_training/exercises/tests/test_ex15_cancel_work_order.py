"""EX15 — Idempotent cancel_work_order API (docs/exercises/practice/ex15-idempotent-cancel-work-order.md).

bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex15_cancel_work_order
"""

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import WorkOrderStatus
from factory_training.maintenance_management.exceptions import InvalidStatusTransitionError

REASON = "Recorded on the wrong machine."


@exercise("EX15")
class TestEX15CancelWorkOrder(ExerciseTestCase):
	def api(self):
		from factory_training.api.maintenance_work_order import cancel_work_order

		return cancel_work_order

	def test_api_is_post_only_and_not_for_guests(self):
		cancel_work_order = self.api()
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[cancel_work_order], ("POST",))
		with self.set_user("Guest"), self.assertRaises(frappe.PermissionError):
			frappe.is_whitelisted(cancel_work_order)

	def test_service_function_exists(self):
		from factory_training.maintenance_management.services.maintenance_service import cancel_work_order

		self.assertTrue(callable(cancel_work_order))

	def test_manager_cancels_a_completed_work_order(self):
		machine = self.make_machine()
		work_order = self.make_completed_work_order(self.make_approved_request(machine.name))

		with self.set_user(self.manager):
			response = self.api()(work_order=work_order.name, reason=REASON)

		self.assertTrue(response["changed"])
		self.assertEqual(response["status"], WorkOrderStatus.CANCELLED)
		self.assertEqual(response["docstatus"], 2)
		saved = frappe.db.get_value(
			"Maintenance Work Order",
			work_order.name,
			["status", "docstatus", "cancellation_reason"],
			as_dict=True,
		)
		self.assertEqual((saved.status, saved.docstatus), (WorkOrderStatus.CANCELLED, 2))
		self.assertEqual(saved.cancellation_reason, REASON)
		# on_cancel still runs: the cancelled work no longer counts for the machine.
		self.assertIsNone(frappe.db.get_value("Machine", machine.name, "last_maintenance_date"))

	def test_second_call_changes_nothing(self):
		work_order = self.make_completed_work_order()
		with self.set_user(self.manager):
			self.api()(work_order=work_order.name, reason=REASON)
			modified = frappe.db.get_value("Maintenance Work Order", work_order.name, "modified")
			again = self.api()(work_order=work_order.name, reason="A different reason")

		self.assertFalse(again["changed"])
		self.assertEqual(again["status"], WorkOrderStatus.CANCELLED)
		saved = frappe.db.get_value(
			"Maintenance Work Order", work_order.name, ["cancellation_reason", "modified"], as_dict=True
		)
		self.assertEqual(saved.cancellation_reason, REASON)
		self.assertEqual(str(saved.modified), str(modified))

	def test_reason_is_required_and_nothing_is_saved_without_it(self):
		work_order = self.make_completed_work_order()
		with self.set_user(self.manager):
			for empty in ("", "   "):
				with self.assertRaises(frappe.ValidationError):
					self.api()(work_order=work_order.name, reason=empty)

		saved = frappe.db.get_value(
			"Maintenance Work Order",
			work_order.name,
			["status", "docstatus", "cancellation_reason"],
			as_dict=True,
		)
		self.assertEqual((saved.status, saved.docstatus), (WorkOrderStatus.COMPLETED, 1))
		self.assertFalse((saved.cancellation_reason or "").strip())

	def test_only_completed_work_orders_can_be_cancelled(self):
		open_work_order = self.make_work_order()
		with self.set_user(self.manager), self.assertRaises(InvalidStatusTransitionError):
			self.api()(work_order=open_work_order.name, reason=REASON)

	def test_technician_cannot_cancel(self):
		work_order = self.make_completed_work_order()
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			self.api()(work_order=work_order.name, reason=REASON)

	def test_permission_is_checked_before_the_idempotency_shortcut(self):
		work_order = self.make_completed_work_order()
		with self.set_user(self.manager):
			self.api()(work_order=work_order.name, reason=REASON)
		# Already cancelled — the technician must still get PermissionError, not "changed": false.
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			self.api()(work_order=work_order.name, reason=REASON)

	def test_unknown_work_order(self):
		with self.set_user(self.manager), self.assertRaises(frappe.DoesNotExistError):
			self.api()(work_order="MWO-DOES-NOT-EXIST", reason=REASON)
