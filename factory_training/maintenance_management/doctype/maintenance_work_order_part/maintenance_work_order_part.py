# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MaintenanceWorkOrderPart(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		amount: DF.Currency
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		part_name: DF.Data | None
		quantity: DF.Float
		spare_part: DF.Link
		unit_cost: DF.Currency
		unit_of_measure: DF.Data | None
	# end: auto-generated types

	# A child table row is never saved on its own: it is always saved as part of its
	# parent Maintenance Work Order. That is why the row's unit_cost and amount are
	# calculated by the parent (see MaintenanceWorkOrder.validate and
	# services/maintenance_cost_service.py) and not here — the parent must recalculate
	# total_parts_cost anyway, and doing all calculations in one place avoids two
	# sources of truth.
	pass
