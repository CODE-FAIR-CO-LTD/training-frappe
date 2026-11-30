"""Business API for Maintenance Work Orders.

    POST /api/method/factory_training.api.maintenance_work_order.create_work_order
    POST /api/method/factory_training.api.maintenance_work_order.assign_technician
    POST /api/method/factory_training.api.maintenance_work_order.start_maintenance
    POST /api/method/factory_training.api.maintenance_work_order.complete_maintenance

All four are idempotent: repeating a call that already succeeded returns the current state
with ``"changed": false`` instead of failing or doing the work twice.
"""

import frappe
from frappe import _

from factory_training.api._responses import work_order_response
from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, MaintenanceType
from factory_training.maintenance_management.queries.maintenance_queries import get_active_technicians
from factory_training.maintenance_management.services import maintenance_service


@frappe.whitelist(methods=["POST"])
def create_work_order(
	maintenance_request: str,
	assigned_technician: str | None = None,
	planned_start_date: str | None = None,
	planned_end_date: str | None = None,
	work_description: str | None = None,
	maintenance_type: str = MaintenanceType.CORRECTIVE,
) -> dict:
	"""Create (or return the existing) work order for an approved request."""
	doc, created = maintenance_service.create_work_order(
		maintenance_request=maintenance_request,
		assigned_technician=assigned_technician,
		planned_start_date=planned_start_date,
		planned_end_date=planned_end_date,
		work_description=work_description,
		maintenance_type=maintenance_type,
	)
	return work_order_response(doc, changed=created)


@frappe.whitelist(methods=["GET"])
def get_technicians() -> list[dict]:
	"""Technicians that can be assigned (for the assignment drop-down in the Vue frontend).

	Managers have no read permission on User (that would expose every account), so the
	frontend cannot list users through the REST API. This endpoint returns only the two
	fields that are needed, and only to users who may create work orders.
	"""
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "create", throw=True)
	return get_active_technicians()


@frappe.whitelist(methods=["POST"])
def assign_technician(work_order: str, technician: str) -> dict:
	previous = frappe.db.get_value(
		MAINTENANCE_WORK_ORDER, work_order, ["status", "assigned_technician"], as_dict=True
	)
	doc = maintenance_service.assign_technician(work_order, technician)
	changed = not previous or (previous.status, previous.assigned_technician) != (
		doc.status,
		doc.assigned_technician,
	)
	return work_order_response(doc, changed=changed)


@frappe.whitelist(methods=["POST"])
def start_maintenance(work_order: str, actual_start_date: str | None = None) -> dict:
	previous_status = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order, "status")
	doc = maintenance_service.start_maintenance(work_order, actual_start_date=actual_start_date)
	return work_order_response(doc, changed=doc.status != previous_status)


@frappe.whitelist(methods=["POST"])
def complete_maintenance(
	work_order: str,
	findings: str,
	solution: str,
	labor_hours: float,
	actual_end_date: str | None = None,
	parts: list | str | None = None,
) -> dict:
	"""Complete an In Progress work order.

	``parts``: optional list of ``{"spare_part": "BRG-6205", "quantity": 2}`` to add.
	Accepts a JSON array or a JSON-encoded string (form-encoded requests send strings).
	"""
	previous_status = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order, "status")
	doc = maintenance_service.complete_maintenance(
		work_order,
		findings=findings,
		solution=solution,
		labor_hours=labor_hours,
		actual_end_date=actual_end_date,
		parts=_parse_parts(parts),
	)
	return work_order_response(doc, changed=doc.status != previous_status)


@frappe.whitelist(methods=["POST"])
def reassign_technician(work_order: str, technician: str, reason: str) -> dict:
	"""EX09: move an Open / In Progress work order to another technician (reason required)."""
	previous = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order, "assigned_technician")
	doc = maintenance_service.reassign_technician(work_order, technician, reason)
	return work_order_response(doc, changed=doc.assigned_technician != previous)


@frappe.whitelist(methods=["POST"])
def cancel_work_order(work_order: str, reason: str) -> dict:
	"""Cancel a Completed work order. Repeating the call returns ``"changed": false``."""
	previous_status = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order, "status")
	doc = maintenance_service.cancel_work_order(work_order, reason=reason)
	return work_order_response(doc, changed=doc.status != previous_status)


@frappe.whitelist(methods=["POST"])
def bulk_assign_technician(work_orders: list | str, technician: str) -> dict:
	"""Assign ``technician`` to every work order in ``work_orders`` (JSON array or string)."""
	names = frappe.parse_json(work_orders) if isinstance(work_orders, str) else work_orders
	if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
		frappe.throw(_("work_orders must be a list of work order names."), frappe.ValidationError)

	results = maintenance_service.bulk_assign_technician(names, technician)
	succeeded = sum(1 for result in results if result["ok"])
	return {"results": results, "succeeded": succeeded, "failed": len(results) - succeeded}


def _parse_parts(parts: list | str | None) -> list[dict]:
	"""Validate the *shape* of the input. Business rules (quantity > 0, active part, prices)
	are checked by the Work Order controller — not repeated here."""
	if parts in (None, ""):
		return []
	parts = frappe.parse_json(parts)
	if not isinstance(parts, list):
		frappe.throw(_("parts must be a list."), frappe.ValidationError)

	cleaned = []
	for index, part in enumerate(parts, start=1):
		if not isinstance(part, dict) or not part.get("spare_part"):
			frappe.throw(
				_("parts[{0}] must be an object with a spare_part and a quantity.").format(index),
				frappe.ValidationError,
			)
		try:
			quantity = float(part.get("quantity"))
		except TypeError, ValueError:
			frappe.throw(_("parts[{0}].quantity must be a number.").format(index), frappe.ValidationError)
		cleaned.append({"spare_part": str(part["spare_part"]), "quantity": quantity})
	return cleaned
