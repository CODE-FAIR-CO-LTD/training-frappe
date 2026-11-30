"""EX02 — Machine.warranty_expiry_date (docs/exercises/practice/ex02-machine-warranty-field.md).

Contract
    * Machine has a field ``warranty_expiry_date`` of type Date (optional).
    * The warranty cannot end before the installation date -> ``frappe.ValidationError``.
    * The rule applies on insert AND on every later save.
"""

import frappe
from frappe.utils import add_days, getdate, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise


@exercise("EX02")
class TestEX02MachineWarranty(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		field = frappe.get_meta("Machine").get_field("warranty_expiry_date")
		self.assertIsNotNone(field, "Not implemented yet: Machine has no field 'warranty_expiry_date'.")

	def test_field_is_an_optional_date(self):
		field = frappe.get_meta("Machine").get_field("warranty_expiry_date")
		self.assertEqual(field.fieldtype, "Date")
		self.assertFalse(field.reqd)

		machine = self.make_machine()  # no warranty -> still valid
		self.assertIsNone(frappe.db.get_value("Machine", machine.name, "warranty_expiry_date"))

	def test_valid_warranty_is_saved(self):
		warranty = add_days(today(), 365)
		machine = self.make_machine(installation_date=add_days(today(), -30), warranty_expiry_date=warranty)

		stored = frappe.db.get_value("Machine", machine.name, "warranty_expiry_date")
		self.assertIsNotNone(stored)
		self.assertEqual(getdate(stored), getdate(warranty))

	def test_warranty_may_end_on_the_installation_day(self):
		day = add_days(today(), -10)
		machine = self.make_machine(installation_date=day, warranty_expiry_date=day)
		self.assertEqual(getdate(machine.warranty_expiry_date), getdate(day))

	def test_expired_warranty_is_allowed(self):
		# An old machine whose warranty already ended is normal data, not an error.
		machine = self.make_machine(
			installation_date=add_days(today(), -800), warranty_expiry_date=add_days(today(), -70)
		)
		self.assertTrue(machine.name)

	def test_warranty_before_installation_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_machine(
				installation_date=add_days(today(), -10), warranty_expiry_date=add_days(today(), -11)
			)

	def test_rule_also_applies_when_an_existing_machine_is_updated(self):
		machine = self.make_machine(installation_date=add_days(today(), -10))
		machine.warranty_expiry_date = add_days(today(), -20)
		with self.assertRaises(frappe.ValidationError):
			machine.save()
