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
