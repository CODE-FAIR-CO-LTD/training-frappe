# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Maintenance Request DocType (submittable).

Two different "states" live on every request — do not confuse them:

``status`` (operational status, our field, driven by the Workflow)
    Draft -> Open -> Approved | Rejected -> (Approved only) Cancelled

``docstatus`` (Frappe's document-submission status, a built-in column)
    0 = Draft (editable), 1 = Submitted (locked), 2 = Cancelled

The mapping between them is fixed by the business and enforced in ``validate``:

    status      docstatus   meaning
    Draft       0           being written by the requester
    Open        0           waiting for a manager's review
    Approved    1           decision recorded and locked
    Rejected    1           decision recorded and locked
    Cancelled   2           approved request withdrawn

See docs/WORKFLOW_GUIDE.md for the diagram.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate, now_datetime, today

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	MachineStatus,
	RequestStatus,
)
from factory_training.maintenance_management.exceptions import (
	DuplicateMaintenanceRequestError,
	InvalidStatusTransitionError,
	MachineNotServiceableError,
)
from factory_training.maintenance_management.utils import is_maintenance_manager

# Which status may follow which. The Workflow decides *who* may press a button; this table
# decides what is *possible at all*. Both are needed: the Workflow is configuration that an
# administrator can edit in the UI, this table is a business invariant that code relies on.
ALLOWED_TRANSITIONS = {
	RequestStatus.DRAFT: {RequestStatus.OPEN},
	# EX11: a manager may send an Open request back to the requester ("Request More Info").
	RequestStatus.OPEN: {RequestStatus.APPROVED, RequestStatus.REJECTED, RequestStatus.DRAFT},
	RequestStatus.APPROVED: {RequestStatus.CANCELLED},
	RequestStatus.REJECTED: set(),
	RequestStatus.CANCELLED: set(),
}

STATUS_DOCSTATUS = {
	RequestStatus.DRAFT: 0,
	RequestStatus.OPEN: 0,
	RequestStatus.APPROVED: 1,
	RequestStatus.REJECTED: 1,
	RequestStatus.CANCELLED: 2,
}

MIN_PROBLEM_DESCRIPTION_LENGTH = 10

# EX06: Service Level Agreement — how many days the maintenance team has per priority.
SLA_DAYS = {
	"Urgent": 1,
	"High": 3,
	"Medium": 7,
	"Low": 14,
}


class MaintenanceRequest(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		amended_from: DF.Link | None
		due_date: DF.Date | None
		machine: DF.Link
		machine_name: DF.Data | None
		naming_series: DF.Literal["MR-.YYYY.-"]
		priority: DF.Literal["Low", "Medium", "High", "Urgent"]
		problem_description: DF.Text
		request_date: DF.Date
		request_number: DF.Data | None
		requested_by: DF.Link | None
		review_comment: DF.SmallText | None
		reviewed_by: DF.Link | None
		reviewed_date: DF.Datetime | None
		status: DF.Literal["Draft", "Open", "Approved", "Rejected", "Cancelled"]
	# end: auto-generated types

	# ------------------------------------------------------------------ lifecycle hooks
	def before_insert(self):
		# Runs once, only for new documents. Two jobs:
		# 1. A new request always starts as Draft — even when it is an *amendment* of a
		#    cancelled request (Frappe copies the old values, including status) or when an
		#    API client sends {"status": "Approved"} in the POST body.
		self.status = RequestStatus.DRAFT
		# 2. Record who reported the problem. Never trust the client for this value.
		self.set_requested_by()

	def validate(self):
		# Runs on insert, save and submit (not on cancel).
		self.set_due_date()
		self.validate_machine()
		self.validate_request_date()
		self.validate_problem_description()
		self.validate_status_change()
		self.validate_duplicate_request()

	def before_save(self):
		# The name (MR-2026-00001) is generated from the naming series before validate().
		# request_number is the human-facing copy used in reports and integrations.
		self.request_number = self.name

	def before_submit(self):
		# Submitting = recording the manager's decision. It happens through the Workflow
		# actions "Approve" or "Reject" (see services/maintenance_service.py).
		self.validate_review_decision()
		self.reviewed_by = frappe.session.user
		self.reviewed_date = now_datetime()

	def on_submit(self):
		# Side effects go *after* the data is valid and written. enqueue_after_commit=True
		# means: send the notification only if the whole transaction commits. If anything
		# later in this request fails and rolls back, nobody is notified about a decision
		# that never happened.
		frappe.enqueue(
			"factory_training.maintenance_management.jobs.notifications.notify_request_decision",
			queue="short",
			enqueue_after_commit=True,
			request_name=self.name,
		)

	def before_cancel(self):
		self.validate_no_active_work_order()
		# Keep status consistent with docstatus even when someone cancels through the
		# generic "Cancel" API instead of the Workflow "Cancel" action.
		self.status = RequestStatus.CANCELLED

	# ------------------------------------------------------------------ validations
	def set_due_date(self):
		"""EX06: due_date is derived from request_date and priority — always on the server.

		In validate() (not before_save) because validate() also runs on submit, and because
		it overwrites whatever value a client sent. The field is read only in the UI, but
		read_only is only a UI hint: the REST API would accept any value.
		"""
		days = SLA_DAYS.get(self.priority)
		self.due_date = add_days(getdate(self.request_date), days) if self.request_date and days else None

	def set_requested_by(self):
		# A manager may log a request on behalf of an operator; everybody else always
		# requests for themselves.
		if not self.requested_by or not is_maintenance_manager():
			self.requested_by = frappe.session.user

	def validate_machine(self):
		if not (self.is_new() or self.has_value_changed("machine")):
			return

		# User Permissions only restrict Link fields that point DIRECTLY at the restricted
		# DocType. A request links to Machine, not to Factory Location, so a user restricted to
		# "Plant B" could still report a Plant A machine through the API (the Desk dropdown
		# hides it, the server did not). Checking read permission on the chosen machine applies
		# the Machine's own User Permission rules (its `location` link) on the server.
		if not frappe.has_permission(MACHINE, "read", self.machine):
			frappe.throw(
				_("You are not permitted to report problems for machine {0}.").format(
					frappe.bold(self.machine)
				),
				frappe.PermissionError,
				title=_("Not Permitted"),
			)

		machine_status = frappe.db.get_value(MACHINE, self.machine, "status")
		if machine_status in MachineStatus.NOT_SERVICEABLE:
			frappe.throw(
				_("Machine {0} is {1}. Maintenance cannot be requested for it.").format(
					frappe.bold(self.machine), _(machine_status)
				),
				exc=MachineNotServiceableError,
				title=_("Machine Not Serviceable"),
			)

	def validate_request_date(self):
		if self.request_date and getdate(self.request_date) > getdate(today()):
			frappe.throw(_("Request Date cannot be in the future."), title=_("Invalid Date"))

	def validate_problem_description(self):
		self.problem_description = (self.problem_description or "").strip()
		if len(self.problem_description) < MIN_PROBLEM_DESCRIPTION_LENGTH:
			frappe.throw(
				_("Please describe the problem in at least {0} characters.").format(
					MIN_PROBLEM_DESCRIPTION_LENGTH
				),
				title=_("Problem Description Too Short"),
			)

	def validate_status_change(self):
		previous = self.get_doc_before_save()
		old_status = previous.status if previous else None

		if self.is_new() and self.status != RequestStatus.DRAFT:
			frappe.throw(_("A new request must start as Draft."), exc=InvalidStatusTransitionError)

		if old_status and old_status != self.status and self.status not in ALLOWED_TRANSITIONS[old_status]:
			frappe.throw(
				_("Maintenance Request cannot change from {0} to {1}.").format(
					frappe.bold(_(old_status)), frappe.bold(_(self.status))
				),
				exc=InvalidStatusTransitionError,
				title=_("Invalid Status Change"),
			)

		# EX11: sending a request back is only useful if the requester learns what is missing.
		# The rule lives here (not only in the service) so the Desk workflow button obeys it too.
		if (
			old_status == RequestStatus.OPEN
			and self.status == RequestStatus.DRAFT
			and not (self.review_comment or "").strip()
		):
			frappe.throw(
				_("Enter a Review Comment that tells the requester which information is missing."),
				title=_("Review Comment Required"),
			)

		# During submit() Frappe has already set docstatus = 1 before calling validate(),
		# so this compares the status with the docstatus that is about to be written.
		expected_docstatus = STATUS_DOCSTATUS[self.status]
		if self.docstatus != expected_docstatus:
			frappe.throw(
				_(
					"Status {0} requires document status {1}. Use the workflow actions to change status."
				).format(frappe.bold(_(self.status)), expected_docstatus),
				exc=InvalidStatusTransitionError,
				title=_("Invalid Status Change"),
			)

	def validate_duplicate_request(self):
		"""Avoid two people reporting the same breakdown twice.

		A request is a duplicate when the same machine already has a request that is
		waiting for review (Open), or when the same person already has a Draft for it.
		"""
		if self.status not in RequestStatus.ACTIVE:
			return

		Request = frappe.qb.DocType(MAINTENANCE_REQUEST)
		duplicate = (
			frappe.qb.from_(Request)
			.select(Request.name)
			.where(
				(Request.machine == self.machine)
				& (Request.name != self.name)
				& (Request.docstatus == 0)
				& (
					(Request.status == RequestStatus.OPEN)
					| ((Request.status == RequestStatus.DRAFT) & (Request.requested_by == self.requested_by))
				)
			)
			.limit(1)
			.run(pluck=True)
		)
		if duplicate:
			frappe.throw(
				_("Machine {0} already has an active maintenance request: {1}").format(
					frappe.bold(self.machine), frappe.bold(duplicate[0])
				),
				exc=DuplicateMaintenanceRequestError,
				title=_("Duplicate Request"),
			)

	def validate_review_decision(self):
		if self.status not in (RequestStatus.APPROVED, RequestStatus.REJECTED):
			frappe.throw(
				_("A request can only be submitted as Approved or Rejected."),
				exc=InvalidStatusTransitionError,
			)

		if self.status == RequestStatus.REJECTED and not (self.review_comment or "").strip():
			frappe.throw(
				_("Please enter a Review Comment that explains why the request is rejected."),
				title=_("Review Comment Required"),
			)

		# Segregation of duties: nobody reviews their own request. (Administrator is exempt
		# so that the site owner can always fix data.)
		if frappe.session.user == self.requested_by and frappe.session.user != "Administrator":
			frappe.throw(
				_("You cannot review a maintenance request that you requested yourself."),
				frappe.PermissionError,
				title=_("Self Review Not Allowed"),
			)

	def validate_no_active_work_order(self):
		work_order = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			{"maintenance_request": self.name, "docstatus": ["<", 2]},
			"name",
		)
		if work_order:
			frappe.throw(
				_("Cancel or delete work order {0} before cancelling this request.").format(
					frappe.bold(work_order)
				),
				title=_("Request In Use"),
			)
