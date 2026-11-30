# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

import frappe

from factory_training.maintenance_management.tests.utils import MaintenanceTestCase, unique

IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]


class TestSparePart(MaintenanceTestCase):
	def test_part_code_is_normalized_and_becomes_the_name(self):
		code = unique("brg-")
		name = self.make_spare_part(part_code=f" {code} ")
		self.assertEqual(name, code.upper())

	def test_duplicate_part_code_is_rejected(self):
		name = self.make_spare_part()
		with self.assertRaises(frappe.DuplicateEntryError):
			self.make_spare_part(part_code=name)

	def test_negative_standard_cost_is_rejected_by_the_framework(self):
		# No Python code in spare_part.py: `non_negative: 1` in the JSON does the work.
		with self.assertRaises(frappe.NonNegativeError):
			self.make_spare_part(standard_cost=-1)

	def test_zero_standard_cost_is_allowed(self):
		name = self.make_spare_part(standard_cost=0)
		self.assertEqual(frappe.db.get_value("Spare Part", name, "standard_cost"), 0)

	def test_part_name_is_mandatory(self):
		with self.assertRaises(frappe.MandatoryError):
			self.make_spare_part(part_name=None)

	def test_invalid_part_code_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_spare_part(part_code="X")  # too short

	def test_unit_of_measure_must_be_a_predefined_value(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_spare_part(unit_of_measure="Bucket")
