# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class FactoryLocation(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		building: DF.Data | None
		description: DF.SmallText | None
		location_name: DF.Data
	# end: auto-generated types

	# This DocType has no custom business rules: everything it needs (mandatory fields,
	# unique names, non-negative numbers) is declared in factory_location.json and enforced by
	# the framework. Do not add code "just in case" — Framework First.
	pass
