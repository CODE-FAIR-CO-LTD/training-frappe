# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from factory_training.maintenance_management.tests.utils import unique


class TestFactoryLocation(IntegrationTestCase):
	def test_location_name_is_the_document_name(self):
		name = unique("Location ")
		doc = frappe.get_doc({"doctype": "Factory Location", "location_name": name}).insert()
		self.assertEqual(doc.name, name)

	def test_location_name_is_mandatory(self):
		# autoname = field:location_name, and naming happens before the mandatory check,
		# so the error comes from the naming step ("Location Name is required").
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": "Factory Location"}).insert()
