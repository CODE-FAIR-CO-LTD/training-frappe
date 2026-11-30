"""EX19 reference tests — integration tests for maintenance_service.assign_technician().

INSTRUCTOR ONLY. Trainees write their own version of this file from the specification in
docs/exercises/practice/ex19-write-integration-tests.md. This reference must:

* pass on the baseline (correct) implementation, and
* fail on EVERY deliberately buggy variant in instructor/solutions/ex19/buggy/.

Run:
    bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_assign_technician
"""

from unittest.mock import patch

import frappe
from frappe.utils import get_datetime

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.exceptions import (
	InvalidStatusTransitionError,
	InvalidTechnicianError,
)
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase

NOTIFY_JOB = "factory_training.maintenance_management.jobs.notifications.notify_technician_assignment"


def stored(name, *fields):
	return frappe.db.get_value(MAINTENANCE_WORK_ORDER, name, list(fields), as_dict=True)


class TestAssignTechnician(MaintenanceTestCase):
	# R1 ----------------------------------------------------------------------------------
	def test_assigning_a_draft_releases_it(self):
		draft = self.make_work_order(assign=False)
		with self.set_user(self.manager):
			result = service.assign_technician(draft.name, self.technician)

		self.assertEqual((result.status, result.assigned_technician), (WorkOrderStatus.OPEN, self.technician))
		saved = stored(draft.name, "status", "assigned_technician", "docstatus")
		self.assertEqual(saved.status, WorkOrderStatus.OPEN)
		self.assertEqual(saved.assigned_technician, self.technician)
		self.assertEqual(saved.docstatus, 0)

	# R2 ----------------------------------------------------------------------------------
	def test_reassigning_an_open_work_order(self):
		work_order = self.make_work_order()  # Open, assigned to self.technician
		with self.set_user(self.manager):
			service.assign_technician(work_order.name, self.other_technician)

		saved = stored(work_order.name, "status", "assigned_technician")
		self.assertEqual(saved.assigned_technician, self.other_technician)
		self.assertEqual(saved.status, WorkOrderStatus.OPEN)

	# R3 ----------------------------------------------------------------------------------
	def test_same_technician_twice_changes_nothing(self):
		work_order = self.make_work_order()
		before = get_datetime(stored(work_order.name, "modified").modified)
		with self.set_user(self.manager):
			service.assign_technician(work_order.name, self.technician)
		self.assertEqual(get_datetime(stored(work_order.name, "modified").modified), before)

	# R4 ----------------------------------------------------------------------------------
	def test_in_progress_work_order_cannot_be_reassigned(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.manager), self.assertRaises(InvalidStatusTransitionError):
			service.assign_technician(work_order.name, self.other_technician)
		self.assertEqual(stored(work_order.name, "assigned_technician").assigned_technician, self.technician)

	# R5 ----------------------------------------------------------------------------------
	def test_technician_cannot_assign(self):
		draft = self.make_work_order(assign=False)
		open_work_order = self.make_work_order()
		for name in (draft.name, open_work_order.name):
			with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
				service.assign_technician(name, self.technician)

	# R6 ----------------------------------------------------------------------------------
	def test_non_technician_is_rejected_and_nothing_changes(self):
		draft = self.make_work_order(assign=False)
		with self.set_user(self.manager), self.assertRaises(InvalidTechnicianError):
			service.assign_technician(draft.name, self.operator)
		saved = stored(draft.name, "status", "assigned_technician")
		self.assertEqual(saved.status, WorkOrderStatus.DRAFT)
		self.assertIsNone(saved.assigned_technician)

	# R7 ----------------------------------------------------------------------------------
	def test_release_queues_the_notification_after_commit(self):
		draft = self.make_work_order(assign=False)
		with patch("frappe.enqueue") as enqueue, self.set_user(self.manager):
			service.assign_technician(draft.name, self.technician)

		calls = [c for c in enqueue.call_args_list if c.args and c.args[0] == NOTIFY_JOB]
		self.assertEqual(len(calls), 1)
		self.assertTrue(calls[0].kwargs["enqueue_after_commit"])
		self.assertEqual(calls[0].kwargs["work_order_name"], draft.name)
