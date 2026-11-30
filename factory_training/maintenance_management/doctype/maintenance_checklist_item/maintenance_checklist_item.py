# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MaintenanceChecklistItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		is_done: DF.Check
		is_mandatory: DF.Check
		item: DF.Data
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		remarks: DF.SmallText | None
	# end: auto-generated types

	# A child row has no lifecycle of its own: the rule "mandatory items must be done" is
	# checked by the parent Maintenance Work Order when it is completed (before_submit).
	pass
