# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from factory_training.maintenance_management.constants import Role
from factory_training.maintenance_management.exceptions import InvalidTechnicianError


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
		# EX04: a Link field only proves that the User exists. Whether the user is a technician
		# is a business rule — the framework cannot know it, so the controller checks it.
		if self.default_technician and not is_active_technician(self.default_technician):
			frappe.throw(
				_("{0} is not an enabled user with the role {1}.").format(
					frappe.bold(self.default_technician), frappe.bold(_(Role.TECHNICIAN))
				),
				exc=InvalidTechnicianError,
				title=_("Invalid Default Technician"),
			)


def is_active_technician(user: str) -> bool:
	return bool(frappe.db.get_value("User", user, "enabled")) and Role.TECHNICIAN in frappe.get_roles(user)
