"""Small helpers shared by several controllers.

Rule of thumb: a helper belongs here only if at least two modules need it. Otherwise keep
it next to the code that uses it.
"""

import re

import frappe
from frappe import _

from factory_training.maintenance_management.constants import Role

CODE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,29}$")


def normalize_code(value: str | None) -> str:
	"""Return a master-data code in its canonical form: trimmed and upper-case.

	``" cnc-001 "`` -> ``"CNC-001"``. Codes are used as document names, so two spellings of
	the same code must not create two documents.
	"""
	return (value or "").strip().upper()


def validate_code(value: str, label: str) -> None:
	"""Throw if ``value`` is not 2-30 characters of A-Z, 0-9 and hyphens."""
	if not CODE_PATTERN.match(value or ""):
		frappe.throw(
			_("{0} must be 2-30 characters long and contain only letters, digits and hyphens: {1}").format(
				_(label), frappe.bold(value)
			),
			title=_("Invalid Code"),
		)


def has_any_role(roles: tuple[str, ...] | list[str], user: str | None = None) -> bool:
	"""True if ``user`` (default: current user) has at least one of ``roles``."""
	return bool(set(roles) & set(frappe.get_roles(user)))


def is_maintenance_manager(user: str | None = None) -> bool:
	return has_any_role((Role.MANAGER, Role.SYSTEM_MANAGER), user)
