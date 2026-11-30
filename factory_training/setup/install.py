"""Install / migrate hooks (registered in hooks.py).

These functions must be **idempotent**: running them twice must give the same result as
running them once, because ``after_migrate`` runs on every ``bench migrate``.
"""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_SETTINGS, Role


def after_install():
	ensure_roles()
	ensure_settings()


def after_migrate():
	ensure_roles()


def before_tests():
	# Tests run on a site that may have been created long before; make sure the basics exist.
	ensure_roles()
	ensure_settings()


def ensure_roles():
	"""Create the four maintenance roles if they are missing.

	Frappe also creates roles that appear in a DocType's permission table when the DocType is
	synced, but relying on that side effect is fragile. Being explicit documents intent.
	"""
	for role_name in Role.ALL_MAINTENANCE_ROLES:
		if not frappe.db.exists("Role", role_name):
			frappe.get_doc({"doctype": "Role", "role_name": role_name, "desk_access": 1}).insert(
				ignore_permissions=True
			)


def ensure_settings():
	"""Save Maintenance Settings once so the default values are stored in the database."""
	settings = frappe.get_single(MAINTENANCE_SETTINGS)
	if settings.default_labor_rate is None or settings.reminder_days_before is None:
		meta = frappe.get_meta(MAINTENANCE_SETTINGS)
		for field in ("enable_maintenance_reminders", "reminder_days_before", "default_labor_rate"):
			if settings.get(field) is None:
				settings.set(field, meta.get_field(field).default)
		settings.flags.ignore_permissions = True
		settings.save()
