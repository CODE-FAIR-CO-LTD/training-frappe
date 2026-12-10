"""EX08 — permission checks for the EX07 machine history API
(docs/exercises/practice/ex08-api-permission-checks.md).

Contract (in addition to EX07)
    * Guest cannot call the API at all.
    * A user without read permission on the Machine (no role, or a User Permission that
      hides the machine's Factory Location) gets ``frappe.PermissionError``.
    * A user without read permission on Maintenance Work Order (e.g. Maintenance User) gets
      ``frappe.PermissionError`` — the history contains maintenance data.
    * A technician only sees the work orders assigned to them; auditors and managers see all.
"""

from unittest.mock import patch

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import FACTORY_LOCATION, Role
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import make_user, unique

API_PATH = "factory_training.api.machine.get_machine_history"


@exercise("EX08")
class TestEX08MachineHistoryPermissions(ExerciseTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.machine = cls.make_machine().name

	def setUp(self):
		super().setUp()
		self.api = frappe.get_attr(API_PATH)  # fails here until EX07/EX08 is implemented

	def complete_as(self, technician):
		request = self.make_approved_request(self.machine)
		work_order = self.make_work_order(request, technician=technician)
		with self.set_user(technician):
			service.start_maintenance(work_order.name)
			service.complete_maintenance(work_order.name, findings="f", solution="s", labor_hours=1)
		return work_order.name

	def names_for(self, user):
		with self.set_user(user):
			return {row["name"] for row in self.api(machine=self.machine, page_length=100)["work_orders"]}

	def test_guest_cannot_call_the_api(self):
		with self.set_user("Guest"), self.assertRaises(frappe.PermissionError):
			frappe.is_whitelisted(self.api)

	def test_user_without_machine_access_is_rejected(self):
		with self.set_user(self.no_role_user), self.assertRaises(frappe.PermissionError):
			self.api(machine=self.machine)

	def test_maintenance_user_cannot_read_maintenance_history(self):
		with self.set_user(self.operator), self.assertRaises(frappe.PermissionError):
			self.api(machine=self.machine)

	def test_technician_sees_only_own_work_orders(self):
		mine = self.complete_as(self.technician)
		theirs = self.complete_as(self.other_technician)

		visible = self.names_for(self.technician)
		self.assertIn(mine, visible)
		self.assertNotIn(theirs, visible)

	def test_auditor_and_manager_see_everything(self):
		first = self.complete_as(self.technician)
		second = self.complete_as(self.other_technician)
		for user in (self.auditor, self.manager):
			with self.subTest(user=user):
				self.assertTrue({first, second} <= self.names_for(user))

	def test_user_permission_on_location_is_respected(self):
		other_location = (
			frappe.get_doc({"doctype": FACTORY_LOCATION, "location_name": unique("EX08 Other Plant ")})
			.insert()
			.name
		)
		restricted = make_user(Role.TECHNICIAN, "ex08-restricted")
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": restricted,
				"allow": FACTORY_LOCATION,
				"for_value": other_location,
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)

		# self.machine is in cls.location, which the restricted technician may not see.
		with self.set_user(restricted), self.assertRaises(frappe.PermissionError):
			self.api(machine=self.machine)

	def test_operator_is_rejected_before_history_query(self):
		with patch(
			"factory_training.api.machine.get_machine_history_page",
			return_value=([], False),
		) as history_query:
			with self.set_user(self.operator):
				with self.assertRaises(frappe.PermissionError):
					self.api(machine=self.machine)
			history_query.assert_not_called()

	def test_user_without_machine_access_is_rejected_before_history_query(self):
		with patch(
			"factory_training.api.machine.get_machine_history_page",
			return_value=([], False),
		) as history_query:
			with self.set_user(self.no_role_user):
				with self.assertRaises(frappe.PermissionError):
					self.api(machine=self.machine)
			history_query.assert_not_called()
