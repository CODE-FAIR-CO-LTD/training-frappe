"""Response shapes shared by the API modules.

Returning a fixed set of keys (instead of the whole document) keeps the API contract
stable: adding a field to the DocType later does not change what clients receive, and
fields a user may not read are never sent by accident.
"""

from frappe.model.document import Document


def request_response(doc: Document, *, changed: bool = True) -> dict:
	return {
		"name": doc.name,
		"status": doc.status,
		"docstatus": doc.docstatus,
		"machine": doc.machine,
		"priority": doc.priority,
		"requested_by": doc.requested_by,
		"reviewed_by": doc.reviewed_by,
		"changed": changed,
	}


def work_order_response(doc: Document, *, changed: bool = True) -> dict:
	return {
		"name": doc.name,
		"status": doc.status,
		"docstatus": doc.docstatus,
		"machine": doc.machine,
		"maintenance_request": doc.maintenance_request,
		"assigned_technician": doc.assigned_technician,
		"actual_start_date": str(doc.actual_start_date) if doc.actual_start_date else None,
		"actual_end_date": str(doc.actual_end_date) if doc.actual_end_date else None,
		"total_labor_cost": doc.total_labor_cost,
		"total_parts_cost": doc.total_parts_cost,
		"total_cost": doc.total_cost,
		"changed": changed,
	}


def machine_history_response(
	machine: str,
	machine_name: str,
	start: int,
	page_length: int,
	items: list[dict],
	has_more: bool,
) -> dict:
	"""Return a fixed payload shape for machine maintenance history."""
	return {
		"machine": machine,
		"machine_name": machine_name,
		"start": start,
		"page_length": page_length,
		"has_more": has_more,
		"work_orders": [
			{
				"name": item.get("name"),
				"status": item.get("status"),
				"maintenance_type": item.get("maintenance_type"),
				"maintenance_request": item.get("maintenance_request"),
				"technician_name": item.get("technician_name"),
				"actual_start_date": item.get("actual_start_date"),
				"actual_end_date": item.get("actual_end_date"),
				"labor_hours": item.get("labor_hours"),
				"total_cost": float(item.get("total_cost") or 0),
				"parts": [
					{
						"spare_part": part.get("spare_part"),
						"part_name": part.get("part_name"),
						"quantity": part.get("quantity"),
						"amount": part.get("amount"),
					}
					for part in item.get("parts", [])
				],
			}
			for item in items
		],
	}
