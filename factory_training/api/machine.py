"""Business API for Machine.

    GET /api/method/factory_training.api.machine.get_machine_history

``methods=["GET"]``: this read-only endpoint can safely be called with GET.

Type hints are part of the contract: Frappe validates them before the function runs and
answers ``FrappeTypeError`` (HTTP 417) for wrong types.
"""

import frappe

from factory_training.api._responses import machine_history_response
from factory_training.maintenance_management.constants import MACHINE, MAINTENANCE_WORK_ORDER
from factory_training.maintenance_management.queries.maintenance_queries import (
	get_machine_history_page,
)


@frappe.whitelist(methods=["GET"])
def get_machine_history(machine: str, start: int = 0, page_length: int = 20) -> dict:
	"""Return maintenance history for ``machine``."""
	frappe.has_permission(MACHINE, "read", throw=True)
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", throw=True)
	machine_doc = frappe.get_doc(MACHINE, machine)
	machine_doc.check_permission("read")
	items, has_more = get_machine_history_page(machine=machine, start=start, page_length=page_length)
	return machine_history_response(
		machine=machine,
		machine_name=machine_doc.machine_name,
		start=start,
		page_length=page_length,
		items=items,
		has_more=has_more,
	)
