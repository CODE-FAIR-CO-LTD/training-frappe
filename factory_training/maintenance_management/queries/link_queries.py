"""Custom link-field queries (the dropdown that appears when you type into a Link field).

Desk form scripts use them with ``frm.set_query(fieldname, () => ({ query: "<dotted path>" }))``.
The signature is fixed by Frappe: (doctype, txt, searchfield, start, page_len, filters).
The result must be a list of tuples: (value, description, ...).

A link query only *filters the dropdown*. It is a convenience, not a security rule — the
controller still validates the value (MaintenanceWorkOrder.validate_assigned_technician).
"""

import frappe
from frappe.query_builder.functions import Concat_ws

from factory_training.maintenance_management.constants import Role


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def technician_query(doctype, txt, searchfield, start, page_len, filters):
	User = frappe.qb.DocType("User")
	HasRole = frappe.qb.DocType("Has Role")
	search = f"%{txt}%"
	return (
		frappe.qb.from_(User)
		.join(HasRole)
		.on((HasRole.parent == User.name) & (HasRole.parenttype == "User"))
		.select(User.name, Concat_ws(" ", User.first_name, User.last_name))
		.distinct()
		.where(HasRole.role == Role.TECHNICIAN)
		.where(User.enabled == 1)
		.where((User.name.like(search)) | (User.full_name.like(search)))
		.orderby(User.full_name)
		.limit(page_len)
		.offset(start)
		.run()
	)
