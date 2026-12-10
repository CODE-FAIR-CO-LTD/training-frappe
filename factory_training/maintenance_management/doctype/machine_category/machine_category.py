# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from factory_training.maintenance_management.constants import Role
from factory_training.maintenance_management.exceptions import InvalidTechnicianError


def is_valid_technician(user: str | None) -> bool:
	"""Check whether a user is enabled and holds the Maintenance Technician role."""
	if not user:
		return False

	enabled = frappe.db.get_value("User", user, "enabled")
	if not enabled:
		return False

	return Role.TECHNICIAN in frappe.get_roles(user)


class MachineCategory(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		category_name: DF.Data
		default_technician: DF.Link | None
		description: DF.SmallText | None
		maintenance_interval_days: DF.Int
	# end: auto-generated types

	def validate(self):
		self.validate_default_technician()

	def validate_default_technician(self):
		if not self.default_technician:
			return

		if not is_valid_technician(self.default_technician):
			frappe.throw(
				_("User {0} is not an active Maintenance Technician.").format(
					frappe.bold(self.default_technician)
				),
				exc=InvalidTechnicianError,
			)
