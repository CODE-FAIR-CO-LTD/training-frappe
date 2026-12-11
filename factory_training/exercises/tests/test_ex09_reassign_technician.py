"""EX09 — reassign a technician (docs/exercises/practice/ex09-reassign-technician.md).

Contract
    Service ``maintenance_service.reassign_technician(work_order_name, technician, reason)`` and
    API ``factory_training.api.maintenance_work_order.reassign_technician(work_order, technician, reason)``
    (POST, returns the same shape as the other work order APIs, incl. "changed").
    * Allowed while the work order is Open or In Progress; otherwise
      ``InvalidStatusTransitionError`` (Draft -> use assign_technician).
    * ``reason`` is required -> frappe.ValidationError.
    * Only users who may write the permlevel-1 field assigned_technician (managers) ->
      otherwise frappe.PermissionError.
    * The new technician must be a valid technician -> InvalidTechnicianError (controller rule).
    * Status and actual_start_date do not change.
    * An "Info" Comment on the work order records old technician, new technician and reason.
    * The new technician is notified: notify_technician_assignment is enqueued with
      enqueue_after_commit=True (also for In Progress work orders).
    * Reassigning to the current technician changes nothing (no comment, changed = False).
"""

from unittest.mock import patch

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.exceptions import (
	InvalidStatusTransitionError,
	InvalidTechnicianError,
)
from factory_training.maintenance_management.services import maintenance_service as service

API_PATH = "factory_training.api.maintenance_work_order.reassign_technician"


@exercise("EX09")
class TestEX09ReassignTechnician(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		self.assertTrue(
			hasattr(service, "reassign_technician"),
			"Not implemented yet: maintenance_service.reassign_technician does not exist.",
		)

	def reassign(self, name, technician, reason="Technician is on sick leave.", user=None):
		with self.set_user(user or self.manager):
			return service.reassign_technician(name, technician, reason)

	def info_comments(self, name):
		return frappe.get_all(
			"Comment",
			filters={
				"reference_doctype": MAINTENANCE_WORK_ORDER,
				"reference_name": name,
				"comment_type": "Info",
			},
			pluck="content",
		)

	def test_reassign_in_progress_work_order(self):
		started = self.make_started_work_order()
		doc = self.reassign(started.name, self.other_technician)

		self.assertEqual(doc.assigned_technician, self.other_technician)
		self.assertEqual(doc.status, WorkOrderStatus.IN_PROGRESS)
		self.assertEqual(
			frappe.db.get_value(MAINTENANCE_WORK_ORDER, started.name, "actual_start_date"),
			started.actual_start_date,
		)

	def test_reassign_open_work_order(self):
		work_order = self.make_work_order()
		doc = self.reassign(work_order.name, self.other_technician)
		self.assertEqual((doc.assigned_technician, doc.status), (self.other_technician, WorkOrderStatus.OPEN))

	def test_comment_records_who_and_why(self):
		started = self.make_started_work_order()
		self.reassign(started.name, self.other_technician, reason="Needs a hydraulics specialist")

		comments = self.info_comments(started.name)
		self.assertEqual(len(comments), 1)
		self.assertIn("Needs a hydraulics specialist", comments[0])
		self.assertIn(self.technician, comments[0])
		self.assertIn(self.other_technician, comments[0])

	def test_reason_is_required(self):
		started = self.make_started_work_order()
		for reason in ("", "   "):
			with self.subTest(reason=reason), self.assertRaises(frappe.ValidationError):
				self.reassign(started.name, self.other_technician, reason=reason)
		self.assertEqual(
			frappe.db.get_value(MAINTENANCE_WORK_ORDER, started.name, "assigned_technician"), self.technician
		)

	def test_technician_cannot_reassign(self):
		started = self.make_started_work_order()
		with self.assertRaises(frappe.PermissionError):
			self.reassign(started.name, self.other_technician, user=self.technician)

	def test_completed_and_draft_work_orders_cannot_be_reassigned(self):
		completed = self.make_completed_work_order()
		with self.assertRaises(InvalidStatusTransitionError):
			self.reassign(completed.name, self.other_technician)

		draft = self.make_work_order(assign=False)
		with self.assertRaises(InvalidStatusTransitionError):
			self.reassign(draft.name, self.other_technician)

	def test_new_technician_must_be_a_technician(self):
		started = self.make_started_work_order()
		with self.assertRaises(InvalidTechnicianError):
			self.reassign(started.name, self.operator)

	def test_new_technician_is_notified_after_commit(self):
		started = self.make_started_work_order()
		with patch("frappe.enqueue") as enqueue:
			self.reassign(started.name, self.other_technician)

		calls = [c for c in enqueue.call_args_list if "notify_technician_assignment" in str(c.args)]
		self.assertEqual(len(calls), 1)
		self.assertTrue(calls[0].kwargs["enqueue_after_commit"])
		self.assertEqual(calls[0].kwargs["work_order_name"], started.name)

	def test_access_moves_to_the_new_technician(self):
		started = self.make_started_work_order()
		self.reassign(started.name, self.other_technician)
		with self.set_user(self.technician):
			self.assertFalse(frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", started.name))
		with self.set_user(self.other_technician):
			done = service.complete_maintenance(started.name, findings="f", solution="s", labor_hours=1)
		self.assertEqual(done.status, WorkOrderStatus.COMPLETED)

	def test_same_technician_is_a_no_op(self):
		started = self.make_started_work_order()
		api = frappe.get_attr(API_PATH)
		with self.set_user(self.manager):
			response = api(work_order=started.name, technician=self.technician, reason="No change")
		self.assertFalse(response["changed"])
		self.assertEqual(self.info_comments(started.name), [])

	def test_api_is_post_only_and_reports_changes(self):
		api = frappe.get_attr(API_PATH)
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[api], ("POST",))

		started = self.make_started_work_order()
		with self.set_user(self.manager):
			response = api(work_order=started.name, technician=self.other_technician, reason="Shift change")
		self.assertTrue(response["changed"])
		self.assertEqual(response["assigned_technician"], self.other_technician)
		self.assertEqual(response["status"], WorkOrderStatus.IN_PROGRESS)
