# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Preventive Maintenance Plan DocType (EX20 reference solution)."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from factory_training.maintenance_management.constants import MACHINE, MachineStatus, Role
from factory_training.maintenance_management.exceptions import (
	InvalidTechnicianError,
	MachineNotServiceableError,
)


class PreventiveMaintenancePlan(Document):
	def validate(self):
		self.validate_interval()
		self.validate_machine()
		self.validate_default_technician()

	def validate_interval(self):
		# non_negative=1 in the JSON already rejects negative numbers; "at least one day" is a
		# business rule the framework cannot know.
		if cint(self.interval_days) < 1:
			frappe.throw(_("Interval (Days) must be at least 1."), title=_("Invalid Interval"))

	def validate_machine(self):
		if not self.is_active:
			return
		machine_status = frappe.db.get_value(MACHINE, self.machine, "status")
		if machine_status in MachineStatus.NOT_SERVICEABLE:
			frappe.throw(
				_("Machine {0} is {1}. An active maintenance plan cannot be set up for it.").format(
					frappe.bold(self.machine), _(machine_status)
				),
				exc=MachineNotServiceableError,
			)

	def validate_default_technician(self):
		if not self.default_technician:
			return
		enabled = frappe.db.get_value("User", self.default_technician, "enabled")
		if not enabled or Role.TECHNICIAN not in frappe.get_roles(self.default_technician):
			frappe.throw(
				_("{0} is not an enabled user with the role {1}.").format(
					frappe.bold(self.default_technician), frappe.bold(_(Role.TECHNICIAN))
				),
				exc=InvalidTechnicianError,
			)
