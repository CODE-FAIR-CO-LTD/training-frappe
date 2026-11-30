"""Shared test fixtures for the Maintenance Management tests.

Principles (see docs/TESTING_GUIDE.md):

* **Controlled data** — every test class creates its own users and master data with a random
  suffix, so tests never depend on sample/production data and never collide with each other.
* **No commits** — ``IntegrationTestCase`` rolls the database back after each test class.
  Nothing here calls ``frappe.db.commit()``.
* **Real users** — business actions run as the user who would perform them
  (``with self.set_user(...)``), so Role Permissions, permlevels and Workflow roles are tested
  for real instead of as Administrator (who bypasses most checks).

This file is not discovered as a test module (its name does not start with ``test_``).
"""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from factory_training.maintenance_management.constants import (
	FACTORY_LOCATION,
	MACHINE,
	MACHINE_CATEGORY,
	MAINTENANCE_WORK_ORDER,
	SPARE_PART,
	MaintenanceType,
	Role,
)
from factory_training.maintenance_management.services import maintenance_service as service


def unique(prefix: str = "") -> str:
	return f"{prefix}{frappe.generate_hash(length=6).upper()}"


def make_user(role: str | None, label: str) -> str:
	email = f"{label}-{frappe.generate_hash(length=8)}@test.example.com"
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": label.title(),
			"user_type": "System User",
			"send_welcome_email": 0,
			"roles": [{"role": role}] if role else [],
		}
	).insert(ignore_permissions=True)
	return email


class MaintenanceTestCase(IntegrationTestCase):
	"""Base class: users for every role, one category/location and two spare parts."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.operator = make_user(Role.USER, "operator")
		cls.other_operator = make_user(Role.USER, "operator2")
		cls.technician = make_user(Role.TECHNICIAN, "tech")
		cls.other_technician = make_user(Role.TECHNICIAN, "tech2")
		cls.manager = make_user(Role.MANAGER, "manager")
		cls.other_manager = make_user(Role.MANAGER, "manager2")
		cls.auditor = make_user(Role.AUDITOR, "auditor")
		cls.no_role_user = make_user(None, "norole")

		cls.category = (
			frappe.get_doc(
				{
					"doctype": MACHINE_CATEGORY,
					"category_name": unique("Test Category "),
					"maintenance_interval_days": 30,
				}
			)
			.insert()
			.name
		)
		cls.location = (
			frappe.get_doc({"doctype": FACTORY_LOCATION, "location_name": unique("Test Location ")})
			.insert()
			.name
		)
		cls.bearing = cls.make_spare_part(standard_cost=100)
		cls.belt = cls.make_spare_part(standard_cost=250.5)

	# ------------------------------------------------------------------ master data
	@classmethod
	def make_machine(cls, **values):
		doc = frappe.get_doc(
			{
				"doctype": MACHINE,
				"machine_code": unique("TM-"),
				"machine_name": "Test Machine",
				"machine_category": cls.category,
				"location": cls.location,
				"installation_date": add_days(today(), -365),
				**values,
			}
		)
		return doc.insert()

	@classmethod
	def make_spare_part(cls, **values):
		doc = frappe.get_doc(
			{
				"doctype": SPARE_PART,
				"part_code": unique("TP-"),
				"part_name": "Test Part",
				"unit_of_measure": "Pcs",
				"standard_cost": 10,
				**values,
			}
		)
		return doc.insert().name

	# ------------------------------------------------------------------ business flow helpers
	def make_request(self, machine=None, *, user=None, send_for_review=True, **values):
		machine = machine or self.make_machine().name
		with self.set_user(user or self.operator):
			return service.create_maintenance_request(
				machine=machine,
				problem_description=values.pop("problem_description", "The machine makes a strange noise."),
				send_for_review=send_for_review,
				**values,
			)

	def make_approved_request(self, machine=None):
		request = self.make_request(machine)
		with self.set_user(self.manager):
			return service.approve_maintenance_request(request.name)

	def make_work_order(self, request=None, *, technician=None, assign=True):
		request = request or self.make_approved_request()
		with self.set_user(self.manager):
			work_order, _created = service.create_work_order(
				maintenance_request=request.name,
				assigned_technician=(technician or self.technician) if assign else None,
			)
		return work_order

	def make_started_work_order(self, request=None):
		work_order = self.make_work_order(request)
		with self.set_user(self.technician):
			return service.start_maintenance(work_order.name)

	def make_completed_work_order(self, request=None, **values):
		work_order = self.make_started_work_order(request)
		with self.set_user(self.technician):
			return service.complete_maintenance(
				work_order.name,
				findings=values.get("findings", "Worn bearing."),
				solution=values.get("solution", "Replaced the bearing."),
				labor_hours=values.get("labor_hours", 2),
				parts=values.get("parts", [{"spare_part": self.bearing, "quantity": 2}]),
			)

	def make_preventive_work_order(self, machine, **values):
		with self.set_user(self.manager):
			return frappe.get_doc(
				{
					"doctype": MAINTENANCE_WORK_ORDER,
					"machine": machine,
					"maintenance_type": MaintenanceType.PREVENTIVE,
					**values,
				}
			).insert()
