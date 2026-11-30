"""Session information for the Vue frontend.

    GET /api/v2/method/factory_training.api.session.get_session_info

The frontend needs to know who is logged in and which maintenance roles they have, to
show the right menu items and buttons. Hiding a button is only a convenience: every
action is checked again on the server (Role Permissions, services, controllers).
"""

import frappe

from factory_training.maintenance_management.constants import Role


@frappe.whitelist(methods=["GET"])
def get_session_info() -> dict:
	roles = set(frappe.get_roles())
	return {
		"user": frappe.session.user,
		"full_name": frappe.utils.get_fullname(frappe.session.user),
		"roles": sorted(roles & {*Role.ALL_MAINTENANCE_ROLES, Role.SYSTEM_MANAGER}),
		"is_manager": bool(roles & {Role.MANAGER, Role.SYSTEM_MANAGER}),
		"is_technician": Role.TECHNICIAN in roles,
	}
