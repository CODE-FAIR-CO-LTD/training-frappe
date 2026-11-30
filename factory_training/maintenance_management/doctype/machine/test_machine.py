# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

"""Machine validation tests.

Run only this file:
    bench --site factory-training.localhost run-tests --doctype "Machine"
"""

import frappe
from frappe.utils import add_days, today

from factory_training.maintenance_management.constants import MachineStatus
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase, unique

# This DocType links to User only through standard fields; do not create Frappe's global
# test users for it.
IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]


class TestMachine(MaintenanceTestCase):
	def test_machine_code_is_normalized_and_becomes_the_name(self):
		code = unique("cnc-")
		machine = self.make_machine(machine_code=f"  {code.lower()} ")
		self.assertEqual(machine.name, code.upper())
		self.assertEqual(machine.machine_code, code.upper())

	def test_duplicate_machine_code_is_rejected(self):
		machine = self.make_machine()
		with self.assertRaises(frappe.DuplicateEntryError):
			self.make_machine(machine_code=machine.machine_code.lower())

	def test_machine_code_with_invalid_characters_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(machine_code="CNC 001!")

	def test_machine_name_is_mandatory(self):
		with self.assertRaises(frappe.MandatoryError):
			self.make_machine(machine_name="")

	def test_status_must_be_a_predefined_value(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(status="Broken")

	def test_installation_date_cannot_be_in_the_future(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(installation_date=add_days(today(), 1))

	def test_last_maintenance_cannot_be_before_installation(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(
				installation_date=add_days(today(), -10), last_maintenance_date=add_days(today(), -20)
			)

	def test_next_maintenance_must_be_after_last_maintenance(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(
				last_maintenance_date=add_days(today(), -5), next_maintenance_date=add_days(today(), -5)
			)

	def test_valid_dates_are_accepted(self):
		machine = self.make_machine(
			last_maintenance_date=add_days(today(), -5), next_maintenance_date=add_days(today(), 25)
		)
		self.assertEqual(machine.status, MachineStatus.ACTIVE)

	def test_machine_with_active_work_order_cannot_be_retired(self):
		machine = self.make_machine()
		self.make_work_order(self.make_approved_request(machine.name))

		machine.reload()
		machine.status = MachineStatus.RETIRED
		with self.assertRaises(frappe.ValidationError):
			machine.save()
