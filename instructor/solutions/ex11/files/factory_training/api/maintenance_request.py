"""Business API for Maintenance Requests.

    POST /api/method/factory_training.api.maintenance_request.create_request
    POST /api/method/factory_training.api.maintenance_request.approve_request
    POST /api/method/factory_training.api.maintenance_request.reject_request
    POST /api/method/factory_training.api.maintenance_request.request_more_info   (EX11)

``methods=["POST"]``: these actions change data, so they must not be callable with GET
(a GET can be triggered by a link, an <img> tag or a browser prefetch).

Type hints are part of the contract: Frappe validates them before the function runs and
answers ``FrappeTypeError`` (HTTP 417) for wrong types.
"""

import frappe

from factory_training.api._responses import request_response
from factory_training.maintenance_management.constants import MAINTENANCE_REQUEST
from factory_training.maintenance_management.services import maintenance_service


@frappe.whitelist(methods=["POST"])
def create_request(
	machine: str,
	problem_description: str,
	priority: str = "Medium",
	request_date: str | None = None,
	send_for_review: bool = True,
) -> dict:
	"""Report a machine problem. Returns the new request (status Open, or Draft)."""
	doc = maintenance_service.create_maintenance_request(
		machine=machine,
		problem_description=problem_description,
		priority=priority,
		request_date=request_date,
		send_for_review=send_for_review,
	)
	return request_response(doc)


@frappe.whitelist(methods=["POST"])
def approve_request(request: str, review_comment: str | None = None) -> dict:
	"""Approve an Open request. Calling it again on an approved request changes nothing."""
	previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
	doc = maintenance_service.approve_maintenance_request(request, review_comment=review_comment)
	return request_response(doc, changed=doc.status != previous_status)


@frappe.whitelist(methods=["POST"])
def reject_request(request: str, review_comment: str) -> dict:
	"""Reject an Open request. A review comment is required."""
	previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
	doc = maintenance_service.reject_maintenance_request(request, review_comment=review_comment)
	return request_response(doc, changed=doc.status != previous_status)


@frappe.whitelist(methods=["POST"])
def request_more_info(request: str, review_comment: str) -> dict:
	"""EX11: send an Open request back to the requester (Open -> Draft) with a question."""
	previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
	doc = maintenance_service.request_more_info(request, review_comment=review_comment)
	return request_response(doc, changed=doc.status != previous_status)
