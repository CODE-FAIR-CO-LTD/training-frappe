# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from factory_training.maintenance_management.tests.utils import unique


class TestMachineCategory(IntegrationTestCase):
	def test_category_name_is_unique(self):
		name = unique("Category ")
		frappe.get_doc({"doctype": "Machine Category", "category_name": name}).insert()
		with self.assertRaises(frappe.DuplicateEntryError):
			frappe.get_doc({"doctype": "Machine Category", "category_name": name}).insert()

	def test_interval_cannot_be_negative(self):
		with self.assertRaises(frappe.NonNegativeError):
			frappe.get_doc(
				{
					"doctype": "Machine Category",
					"category_name": unique("Category "),
					"maintenance_interval_days": -1,
				}
			).insert()
