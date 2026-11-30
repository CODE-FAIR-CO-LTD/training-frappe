"""Document-level permission rules that Role Permissions cannot express.

Role Permissions answer "may a *Maintenance Technician* read *Maintenance Work Orders*?".
They cannot answer "may *this* technician read *this* work order?". Two hooks in hooks.py
add that rule:

``has_permission``  — called when ONE document is opened, saved, submitted ...
                      (``frappe.has_permission``, ``doc.check_permission``, REST GET /document/X)
``permission_query_conditions`` — adds a WHERE clause to LIST queries
                      (``frappe.get_list``, list view, REST GET /document, reports using
                      ``frappe.qb.get_query(..., ignore_permissions=False)``)

You need BOTH: without the query condition the technician would see other people's work
orders in the list; without has_permission they could still open one by guessing its name.

Important (Frappe v16): a has_permission hook can only *deny*. Returning ``False`` (or
``None``!) denies access; return ``True`` when your rule does not apply.
"""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, Role

# Users with any of these roles see all work orders.
UNRESTRICTED_ROLES = {Role.MANAGER, Role.AUDITOR, Role.SYSTEM_MANAGER}


def is_restricted_technician(user: str | None = None) -> bool:
	"""A technician who is not also a manager/auditor only sees assigned work orders."""
	user = user or frappe.session.user
	if user == "Administrator":
		return False
	roles = set(frappe.get_roles(user))
	return Role.TECHNICIAN in roles and not (roles & UNRESTRICTED_ROLES)


def has_work_order_permission(doc, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if not is_restricted_technician(user):
		return True

	# Decide on the value STORED IN THE DATABASE, not on the in-memory document.
	# Desk's form save (frappe.desk.form.save.savedocs) and frappe.client.save build the
	# document from JSON sent by the browser and *then* check permission. A technician could
	# send {"name": "<someone else's work order>", "assigned_technician": "<me>", ...}:
	# checking doc.assigned_technician would say "yes, assigned to you", and although Frappe
	# later resets the permlevel-1 field, all their other changes would be saved.
	if doc.is_new():
		return doc.assigned_technician == user  # technicians cannot create anyway
	return doc.get_db_value("assigned_technician") == user


def work_order_query_conditions(user=None, doctype=None) -> str:
	user = user or frappe.session.user
	if is_restricted_technician(user):
		# Always escape values that you put into SQL.
		return f"`tab{MAINTENANCE_WORK_ORDER}`.`assigned_technician` = {frappe.db.escape(user)}"
	return ""
