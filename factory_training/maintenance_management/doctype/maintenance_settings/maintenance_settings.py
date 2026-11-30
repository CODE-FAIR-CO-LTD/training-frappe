# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MaintenanceSettings(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		default_labor_rate: DF.Currency
		enable_maintenance_reminders: DF.Check
		reminder_days_before: DF.Int
	# end: auto-generated types

	# A *Single* DocType (issingle = 1) stores exactly one record, in the tabSingles table.
	# Use it for configuration instead of hard-coding numbers in Python.
	# Read a value with: frappe.db.get_single_value("Maintenance Settings", "reminder_days_before")
	pass
