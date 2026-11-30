"""Workflow and document lifecycle tests (Maintenance Request + Work Order).

Every transition is performed as the user who would do it in real life, through the same
service functions the API uses.
"""

import frappe
from frappe.model.workflow import WorkflowTransitionError, apply_workflow
from frappe.utils import get_datetime, getdate, today

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	MachineStatus,
	RequestStatus,
	WorkOrderAction,
	WorkOrderStatus,
)
from factory_training.maintenance_management.exceptions import (
	IncompleteWorkOrderError,
	InvalidStatusTransitionError,
)
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


def run_action(doctype: str, name: str, action: str):
	"""apply_workflow() expects a Document (or its dict), not just a name."""
	return apply_workflow(frappe.get_doc(doctype, name), action)


class TestMaintenanceRequestWorkflow(MaintenanceTestCase):
	def test_draft_open_approved(self):
		request = self.make_request(send_for_review=False)
		self.assertEqual((request.status, request.docstatus), (RequestStatus.DRAFT, 0))

		with self.set_user(self.operator):
			request = run_action(MAINTENANCE_REQUEST, request.name, "Send for Review")
		self.assertEqual((request.status, request.docstatus), (RequestStatus.OPEN, 0))

		with self.set_user(self.manager):
			request = service.approve_maintenance_request(request.name, review_comment="OK, go ahead.")
		self.assertEqual((request.status, request.docstatus), (RequestStatus.APPROVED, 1))
		self.assertEqual(request.reviewed_by, self.manager)
		self.assertIsNotNone(request.reviewed_date)
		self.assertEqual(request.review_comment, "OK, go ahead.")

	def test_reject_requires_a_comment(self):
		request = self.make_request()
		with self.set_user(self.manager):
			with self.assertRaises(frappe.ValidationError):
				service.reject_maintenance_request(request.name, review_comment="")
			request = service.reject_maintenance_request(request.name, review_comment="Not a fault.")
		self.assertEqual((request.status, request.docstatus), (RequestStatus.REJECTED, 1))

	def test_operator_cannot_approve(self):
		request = self.make_request()
		with self.set_user(self.operator), self.assertRaises(frappe.PermissionError):
			service.approve_maintenance_request(request.name)

	def test_manager_cannot_approve_own_request(self):
		request = self.make_request(user=self.manager)
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			service.approve_maintenance_request(request.name)

		# ... but another manager can.
		with self.set_user(self.other_manager):
			request = service.approve_maintenance_request(request.name)
		self.assertEqual(request.status, RequestStatus.APPROVED)

	def test_draft_cannot_be_approved_directly(self):
		request = self.make_request(send_for_review=False)
		with self.set_user(self.manager), self.assertRaises(InvalidStatusTransitionError):
			service.approve_maintenance_request(request.name)

	def test_workflow_rejects_actions_that_are_not_allowed_in_the_current_state(self):
		request = self.make_approved_request()
		with self.set_user(self.manager), self.assertRaises(WorkflowTransitionError):
			run_action(MAINTENANCE_REQUEST, request.name, "Reject")

	def test_approve_is_idempotent(self):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			again = service.approve_maintenance_request(request.name)
		self.assertEqual(again.status, RequestStatus.APPROVED)
		self.assertEqual(get_datetime(again.modified), get_datetime(request.modified))  # nothing written

	def test_approved_request_with_active_work_order_cannot_be_cancelled(self):
		request = self.make_approved_request()
		self.make_work_order(request)
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			run_action(MAINTENANCE_REQUEST, request.name, "Cancel")

	def test_approved_request_without_work_order_can_be_cancelled(self):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			request = run_action(MAINTENANCE_REQUEST, request.name, "Cancel")
		self.assertEqual((request.status, request.docstatus), (RequestStatus.CANCELLED, 2))


class TestWorkOrderWorkflow(MaintenanceTestCase):
	def test_full_lifecycle_updates_the_machine(self):
		machine = self.make_machine()
		request = self.make_approved_request(machine.name)

		work_order = self.make_work_order(request)
		self.assertEqual((work_order.status, work_order.docstatus), (WorkOrderStatus.OPEN, 0))
		self.assertEqual(work_order.assigned_technician, self.technician)

		with self.set_user(self.technician):
			work_order = service.start_maintenance(work_order.name)
		self.assertEqual(work_order.status, WorkOrderStatus.IN_PROGRESS)
		self.assertIsNotNone(work_order.actual_start_date)
		self.assertEqual(
			frappe.db.get_value(MACHINE, machine.name, "status"), MachineStatus.UNDER_MAINTENANCE
		)

		with self.set_user(self.technician):
			work_order = service.complete_maintenance(
				work_order.name,
				findings="Loose belt.",
				solution="Tightened and aligned the belt.",
				labor_hours=1.5,
				parts=[{"spare_part": self.belt, "quantity": 1}],
			)
		self.assertEqual((work_order.status, work_order.docstatus), (WorkOrderStatus.COMPLETED, 1))
		self.assertEqual(work_order.total_parts_cost, 250.5)

		machine.reload()
		self.assertEqual(machine.status, MachineStatus.ACTIVE)
		self.assertEqual(getdate(machine.last_maintenance_date), getdate(today()))
		# Category interval is 30 days (see MaintenanceTestCase.setUpClass).
		self.assertEqual((getdate(machine.next_maintenance_date) - getdate(today())).days, 30)

	def test_cannot_complete_without_required_information(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician), self.assertRaises(IncompleteWorkOrderError):
			service.complete_maintenance(work_order.name, findings="", solution="Fixed", labor_hours=1)

	def test_cannot_complete_without_labor_hours(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician), self.assertRaises(IncompleteWorkOrderError):
			service.complete_maintenance(work_order.name, findings="Dirty", solution="Cleaned", labor_hours=0)

	def test_cannot_complete_work_that_was_not_started(self):
		work_order = self.make_work_order()
		with self.set_user(self.technician), self.assertRaises(InvalidStatusTransitionError):
			service.complete_maintenance(work_order.name, findings="x", solution="y", labor_hours=1)

	def test_direct_submit_cannot_skip_in_progress(self):
		work_order = self.make_work_order()
		with self.set_user(self.technician):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			doc.update({"findings": "x", "solution": "y", "labor_hours": 1})
			with self.assertRaises(InvalidStatusTransitionError):
				doc.submit()

	def test_saving_completed_status_without_submit_is_rejected(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			doc.status = WorkOrderStatus.COMPLETED
			with self.assertRaises(InvalidStatusTransitionError):
				doc.save()

	def test_release_requires_a_technician(self):
		work_order = self.make_work_order(assign=False)
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.RELEASE)

	def test_technician_cannot_release(self):
		work_order = self.make_work_order(assign=False)
		with self.set_user(self.manager):
			work_order.assigned_technician = self.technician
			work_order.save()
		with (
			self.set_user(self.technician),
			self.assertRaises((frappe.PermissionError, WorkflowTransitionError)),
		):
			run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.RELEASE)

	def test_cancel_requires_a_reason_and_restores_machine_dates(self):
		machine = self.make_machine()
		work_order = self.make_completed_work_order(self.make_approved_request(machine.name))
		self.assertIsNotNone(frappe.db.get_value(MACHINE, machine.name, "last_maintenance_date"))

		with self.set_user(self.manager):
			with self.assertRaises(frappe.ValidationError):
				run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.CANCEL)

			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			doc.cancellation_reason = "Recorded on the wrong machine."
			doc.save()  # update after submit: allowed because the field has allow_on_submit
			doc = run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.CANCEL)

		self.assertEqual((doc.status, doc.docstatus), (WorkOrderStatus.CANCELLED, 2))
		# The cancelled work no longer counts as the machine's last maintenance.
		self.assertIsNone(frappe.db.get_value(MACHINE, machine.name, "last_maintenance_date"))

	def test_technician_cannot_cancel(self):
		work_order = self.make_completed_work_order()
		with (
			self.set_user(self.technician),
			self.assertRaises((frappe.PermissionError, WorkflowTransitionError)),
		):
			run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.CANCEL)

	def test_amended_work_order_starts_as_draft(self):
		work_order = self.make_completed_work_order()
		with self.set_user(self.manager):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			doc.cancellation_reason = "Wrong labor hours."
			doc.save()
			run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.CANCEL)

			# What Desk's "Amend" button does: copy without no_copy fields, as a new draft.
			amended = frappe.copy_doc(
				frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name), ignore_no_copy=False
			)
			amended.docstatus = 0
			amended.amended_from = work_order.name
			amended.insert()

		self.assertEqual((amended.status, amended.docstatus), (WorkOrderStatus.DRAFT, 0))
		self.assertTrue(amended.name.startswith("MWO-"))
		self.assertFalse(amended.findings)  # no_copy fields are not copied

	def test_actions_are_idempotent(self):
		request = self.make_approved_request()
		first = self.make_work_order(request)
		with self.set_user(self.manager):
			again, created = service.create_work_order(maintenance_request=request.name)
		self.assertFalse(created)
		self.assertEqual(again.name, first.name)

		with self.set_user(self.manager):
			reassigned = service.assign_technician(first.name, self.technician)
		self.assertEqual(reassigned.status, WorkOrderStatus.OPEN)

		with self.set_user(self.technician):
			started = service.start_maintenance(first.name)
			started_again = service.start_maintenance(first.name)
		self.assertEqual(started.actual_start_date, started_again.actual_start_date)

		with self.set_user(self.technician):
			completed = service.complete_maintenance(first.name, findings="a", solution="b", labor_hours=1)
			completed_again = service.complete_maintenance(
				first.name, findings="CHANGED", solution="b", labor_hours=9
			)
		self.assertEqual(completed_again.findings, completed.findings)
		self.assertEqual(frappe.db.count(MAINTENANCE_WORK_ORDER, {"maintenance_request": request.name}), 1)
		self.assertEqual(
			frappe.db.get_value(MAINTENANCE_REQUEST, request.name, "status"), RequestStatus.APPROVED
		)
