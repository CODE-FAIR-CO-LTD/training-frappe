# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MachineCategory(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		category_name: DF.Data
		description: DF.SmallText | None
		maintenance_interval_days: DF.Int
	# end: auto-generated types

	# This DocType has no custom business rules: everything it needs (mandatory fields,
	# unique names, non-negative numbers) is declared in machine_category.json and enforced by
	# the framework. Do not add code "just in case" — Framework First.
	pass
