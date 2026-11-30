"""Permission tests: Role Permissions, If Owner, permlevel, row-level hooks, User Permissions.

Security must be enforced on the server. Every test here bypasses the UI completely and
talks to the ORM / list API the way a malicious client could through the REST API.
"""

import frappe

from factory_training.maintenance_management.constants import (
	FACTORY_LOCATION,
	MACHINE,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
)
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase, unique


class TestRolePermissions(MaintenanceTestCase):
	def test_operator_reads_only_own_requests(self):
		own = self.make_request()
		other = self.make_request(user=self.other_operator)

		with self.set_user(self.operator):
			visible = frappe.get_list(MAINTENANCE_REQUEST, pluck="name")
			self.assertIn(own.name, visible)
			self.assertNotIn(other.name, visible)
			self.assertFalse(frappe.has_permission(MAINTENANCE_REQUEST, "read", other.name))

	def test_manager_reads_all_requests(self):
		first = self.make_request()
		second = self.make_request(user=self.other_operator)
		with self.set_user(self.manager):
			visible = frappe.get_list(MAINTENANCE_REQUEST, pluck="name", limit=0)
		self.assertTrue({first.name, second.name} <= set(visible))

	def test_auditor_can_read_but_not_modify(self):
		machine = self.make_machine()
		request = self.make_request(machine.name)
		with self.set_user(self.auditor):
			self.assertTrue(frappe.has_permission(MAINTENANCE_REQUEST, "read", request.name))
			self.assertFalse(frappe.has_permission(MAINTENANCE_REQUEST, "write", request.name))
			self.assertFalse(frappe.has_permission(MACHINE, "write", machine.name))
			doc = frappe.get_doc(MACHINE, machine.name)
			doc.machine_name = "Changed by auditor"
			with self.assertRaises(frappe.PermissionError):
				doc.save()

	def test_user_without_maintenance_role_sees_nothing(self):
		self.make_request()
		with self.set_user(self.no_role_user), self.assertRaises(frappe.PermissionError):
			frappe.get_list(MAINTENANCE_REQUEST)


class TestWorkOrderRowLevelPermissions(MaintenanceTestCase):
	def test_technician_lists_only_assigned_work_orders(self):
		mine = self.make_work_order()
		theirs = self.make_work_order(technician=self.other_technician)

		with self.set_user(self.technician):
			visible = frappe.get_list(MAINTENANCE_WORK_ORDER, pluck="name", limit=0)
		self.assertIn(mine.name, visible)
		self.assertNotIn(theirs.name, visible)

	def test_technician_cannot_open_unassigned_work_order_by_name(self):
		theirs = self.make_work_order(technician=self.other_technician)
		with self.set_user(self.technician):
			self.assertFalse(frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", theirs.name))
			with self.assertRaises(frappe.PermissionError):
				frappe.get_doc(MAINTENANCE_WORK_ORDER, theirs.name).check_permission("read")

	def test_technician_cannot_take_over_a_work_order_by_sending_their_own_name(self):
		"""Regression test: the permission hook must check the stored assignment."""
		theirs = self.make_started_work_order()  # assigned to self.technician
		with self.set_user(self.other_technician):
			# Simulates Desk's savedocs / frappe.client.save: the document comes from the client.
			doc = frappe.get_doc(theirs.as_dict())
			doc.assigned_technician = self.other_technician
			doc.findings = "Overwritten by another technician"
			with self.assertRaises(frappe.PermissionError):
				doc.save()
		self.assertIsNone(frappe.db.get_value(MAINTENANCE_WORK_ORDER, theirs.name, "findings"))

	def test_auditor_lists_all_work_orders(self):
		first = self.make_work_order()
		second = self.make_work_order(technician=self.other_technician)
		with self.set_user(self.auditor):
			visible = frappe.get_list(MAINTENANCE_WORK_ORDER, pluck="name", limit=0)
		self.assertTrue({first.name, second.name} <= set(visible))

	def test_technician_cannot_change_manager_fields(self):
		# labor_rate and assigned_technician are permlevel 1. Frappe silently restores the old
		# value when a user without permlevel-1 write access sends a new one.
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			doc.labor_rate = 1
			doc.assigned_technician = self.other_technician
			doc.findings = "Technician may write this."
			doc.save()

		doc.reload()
		self.assertEqual(doc.labor_rate, work_order.labor_rate)
		self.assertEqual(doc.assigned_technician, self.technician)
		self.assertEqual(doc.findings, "Technician may write this.")


class TestUserPermissions(MaintenanceTestCase):
	def test_user_permission_restricts_machines_by_location(self):
		other_location = (
			frappe.get_doc({"doctype": FACTORY_LOCATION, "location_name": unique("Other Plant ")})
			.insert()
			.name
		)
		allowed = self.make_machine()  # in cls.location
		hidden = self.make_machine(location=other_location)

		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": self.operator,
				"allow": FACTORY_LOCATION,
				"for_value": self.location,
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)

		with self.set_user(self.operator):
			visible = frappe.get_list(
				MACHINE, filters={"name": ["in", [allowed.name, hidden.name]]}, pluck="name"
			)
		self.assertEqual(visible, [allowed.name])

	def test_user_permission_also_applies_when_reporting_a_machine_through_the_api(self):
		"""Regression test: Maintenance Request links to Machine, not to Factory Location, so the
		User Permission alone does not stop a direct API insert. The controller must check it."""
		other_location = (
			frappe.get_doc({"doctype": FACTORY_LOCATION, "location_name": unique("Other Plant ")})
			.insert()
			.name
		)
		allowed = self.make_machine()  # in cls.location
		forbidden = self.make_machine(location=other_location)
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": self.other_operator,
				"allow": FACTORY_LOCATION,
				"for_value": self.location,
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)

		ok = self.make_request(allowed.name, user=self.other_operator)
		self.assertEqual(ok.machine, allowed.name)
		with self.assertRaises(frappe.PermissionError):
			self.make_request(forbidden.name, user=self.other_operator)
