"""Transaction tests: rollback, savepoints and concurrency-safe duplicate prevention."""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.exceptions import IncompleteWorkOrderError
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


class TestTransactionRollback(MaintenanceTestCase):
	def test_failed_completion_does_not_keep_partial_changes(self):
		"""complete_maintenance() saves the technician's data, then submits.

		If the submit fails, the first save must be undone too (savepoint), even though this
		test catches the exception and continues in the same transaction.
		"""
		work_order = self.make_started_work_order()

		with self.set_user(self.technician):
			with self.assertRaises(IncompleteWorkOrderError):
				service.complete_maintenance(
					work_order.name,
					findings="This text must not be saved.",
					solution="",  # missing -> before_submit fails
					labor_hours=3,
					parts=[{"spare_part": self.bearing, "quantity": 1}],
				)

		saved = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			work_order.name,
			["findings", "labor_hours", "status", "docstatus"],
			as_dict=True,
		)
		self.assertIsNone(saved.findings)
		self.assertEqual(saved.labor_hours, 0)
		self.assertEqual((saved.status, saved.docstatus), (WorkOrderStatus.IN_PROGRESS, 0))
		self.assertEqual(frappe.db.count("Maintenance Work Order Part", {"parent": work_order.name}), 0)

	def test_work_order_can_be_completed_after_a_failed_attempt(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			with self.assertRaises(IncompleteWorkOrderError):
				service.complete_maintenance(work_order.name, findings="x", solution="y", labor_hours=0)
			completed = service.complete_maintenance(
				work_order.name, findings="x", solution="y", labor_hours=1
			)
		self.assertEqual(completed.status, WorkOrderStatus.COMPLETED)

	def test_failed_assignment_also_undoes_the_work_order_insert(self):
		"""create_work_order() = insert + assign + release. If assigning fails, no work order
		may be left behind (otherwise the next call would find a half-created one)."""
		request = self.make_approved_request()
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			# An operator is not a technician -> InvalidTechnicianError during assignment.
			service.create_work_order(maintenance_request=request.name, assigned_technician=self.operator)

		self.assertEqual(frappe.db.count(MAINTENANCE_WORK_ORDER, {"maintenance_request": request.name}), 0)


class TestDuplicatePrevention(MaintenanceTestCase):
	def test_repeated_create_work_order_calls_create_one_document(self):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			names = {service.create_work_order(maintenance_request=request.name)[0].name for _ in range(3)}
		self.assertEqual(len(names), 1)
		self.assertEqual(frappe.db.count(MAINTENANCE_WORK_ORDER, {"maintenance_request": request.name}), 1)

	def test_create_work_order_locks_the_request_row(self):
		"""The service reads the request with SELECT ... FOR UPDATE."""
		request = self.make_approved_request()
		queries = []
		original_sql = frappe.db.sql

		def spy(query, *args, **kwargs):
			queries.append(str(query))
			return original_sql(query, *args, **kwargs)

		frappe.db.sql = spy
		try:
			with self.set_user(self.manager):
				service.create_work_order(maintenance_request=request.name)
		finally:
			frappe.db.sql = original_sql

		self.assertTrue(any("for update" in q.lower() and "Maintenance Request" in q for q in queries))
