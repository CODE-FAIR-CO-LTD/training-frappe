# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestMaintenanceSettings(IntegrationTestCase):
	def test_defaults_are_available(self):
		self.assertIsNotNone(frappe.db.get_single_value("Maintenance Settings", "reminder_days_before"))
		self.assertIsNotNone(frappe.db.get_single_value("Maintenance Settings", "default_labor_rate"))

	def test_negative_reminder_days_are_rejected(self):
		settings = frappe.get_single("Maintenance Settings")
		settings.reminder_days_before = -1
		with self.assertRaises(frappe.NonNegativeError):
			settings.save()
