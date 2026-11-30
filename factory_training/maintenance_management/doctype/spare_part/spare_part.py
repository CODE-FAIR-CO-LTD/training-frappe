# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Spare Part DocType.

Notice what is *not* in this file:

* "part_code must be unique"   -> ``unique: 1`` + ``autoname: field:part_code`` in spare_part.json
* "part_name is mandatory"     -> ``reqd: 1`` in spare_part.json
* "standard_cost >= 0"         -> ``non_negative: 1`` in spare_part.json
                                  (Frappe raises frappe.NonNegativeError on save)

Declarative rules in the DocType JSON are enforced by the framework for every entry point
(Desk, REST API, Data Import). Only rules that cannot be declared belong in Python.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER
from factory_training.maintenance_management.utils import normalize_code, validate_code


class SparePart(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		description: DF.SmallText | None
		is_active: DF.Check
		part_code: DF.Data
		part_name: DF.Data
		standard_cost: DF.Currency
		unit_of_measure: DF.Literal["Pcs", "Set", "Box", "Kg", "Litre", "Metre"]
	# end: auto-generated types

	def before_insert(self):
		# Same reason as Machine.before_insert: the name comes from part_code, and the name is
		# assigned right after this method returns.
		self.part_code = normalize_code(self.part_code)

	def validate(self):
		validate_code(self.part_code, "Part Code")
		self.part_name = (self.part_name or "").strip()
		self.warn_if_deactivated_while_in_use()

	def warn_if_deactivated_while_in_use(self):
		"""Deactivating is allowed, but tell the user that open work orders still use the part."""
		if self.is_new() or self.is_active or not self.has_value_changed("is_active"):
			return

		# One query with a JOIN instead of loading every work order and its rows (N+1).
		WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
		Part = frappe.qb.DocType("Maintenance Work Order Part")
		open_orders = (
			frappe.qb.from_(Part)
			.join(WorkOrder)
			.on(WorkOrder.name == Part.parent)
			.select(WorkOrder.name)
			.distinct()
			.where((Part.spare_part == self.name) & (WorkOrder.docstatus == 0))
			.limit(5)
			.run(pluck=True)
		)
		if open_orders:
			frappe.msgprint(
				_("Spare Part {0} is still used in open work orders: {1}").format(
					frappe.bold(self.name), ", ".join(open_orders)
				),
				title=_("Part Still In Use"),
				indicator="orange",
			)
