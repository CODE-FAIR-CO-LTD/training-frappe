# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Maintenance Work Order DocType (submittable).

This controller demonstrates the complete document lifecycle:

    insert   : before_insert -> validate -> before_save -> [INSERT] -> on_update
    save     : validate -> before_save -> [UPDATE] -> on_update
    submit   : validate -> before_submit -> [UPDATE docstatus=1] -> on_update -> on_submit
    cancel   : before_cancel -> [UPDATE docstatus=2] -> on_cancel

Operational status vs. docstatus (see docs/WORKFLOW_GUIDE.md):

    status        docstatus   who works on it
    Draft         0           Maintenance Manager plans the work
    Open          0           released to the assigned technician
    In Progress   0           technician is working, records findings and parts
    Completed     1           locked: costs are final, machine history updated
    Cancelled     2           a completed work order was reversed (reason required)

What this controller does NOT do: decide which *user* may press which button. That is the
job of Role Permissions (who may read/write/submit), permlevel 1 (who may edit planning
fields), the has_permission hook (technicians see only their own work orders) and the
Workflow (who may perform which transition).
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, getdate, now_datetime

from factory_training.maintenance_management.constants import (
	MACHINE,
	MACHINE_CATEGORY,
	MAINTENANCE_REQUEST,
	MAINTENANCE_SETTINGS,
	MAINTENANCE_WORK_ORDER,
	MachineStatus,
	MaintenanceType,
	RequestStatus,
	Role,
	WorkOrderStatus,
)
from factory_training.maintenance_management.doctype.machine_category.machine_category import (
	is_active_technician,
)
from factory_training.maintenance_management.exceptions import (
	DuplicateWorkOrderError,
	IncompleteWorkOrderError,
	InvalidStatusTransitionError,
	InvalidTechnicianError,
	MachineNotServiceableError,
	OverlappingWorkOrderError,
)
from factory_training.maintenance_management.services.maintenance_cost_service import (
	calculate_maintenance_cost,
	set_unit_costs_from_master,
)

ALLOWED_TRANSITIONS = {
	WorkOrderStatus.DRAFT: {WorkOrderStatus.OPEN},
	WorkOrderStatus.OPEN: {WorkOrderStatus.IN_PROGRESS},
	WorkOrderStatus.IN_PROGRESS: {WorkOrderStatus.COMPLETED},
	WorkOrderStatus.COMPLETED: {WorkOrderStatus.CANCELLED},
	WorkOrderStatus.CANCELLED: set(),
}

STATUS_DOCSTATUS = {
	WorkOrderStatus.DRAFT: 0,
	WorkOrderStatus.OPEN: 0,
	WorkOrderStatus.IN_PROGRESS: 0,
	WorkOrderStatus.COMPLETED: 1,
	WorkOrderStatus.CANCELLED: 2,
}


class MaintenanceWorkOrder(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		from factory_training.maintenance_management.doctype.maintenance_checklist_item.maintenance_checklist_item import (
			MaintenanceChecklistItem,
		)
		from factory_training.maintenance_management.doctype.maintenance_work_order_part.maintenance_work_order_part import (
			MaintenanceWorkOrderPart,
		)

		actual_end_date: DF.Datetime | None
		actual_start_date: DF.Datetime | None
		amended_from: DF.Link | None
		assigned_technician: DF.Link | None
		cancellation_reason: DF.SmallText | None
		checklist: DF.Table[MaintenanceChecklistItem]
		findings: DF.Text | None
		labor_hours: DF.Float
		labor_rate: DF.Currency
		machine: DF.Link
		machine_name: DF.Data | None
		maintenance_request: DF.Link | None
		maintenance_type: DF.Literal["Corrective", "Preventive", "Inspection"]
		overtime_hours: DF.Float
		parts: DF.Table[MaintenanceWorkOrderPart]
		planned_end_date: DF.Date | None
		planned_start_date: DF.Date | None
		solution: DF.Text | None
		status: DF.Literal["Draft", "Open", "In Progress", "Completed", "Cancelled"]
		technician_name: DF.Data | None
		total_cost: DF.Currency
		total_labor_cost: DF.Currency
		total_parts_cost: DF.Currency
		work_description: DF.Text | None
		work_order_number: DF.Data | None
	# end: auto-generated types

	# ------------------------------------------------------------------ lifecycle hooks
	def before_insert(self):
		# Amendments and API clients may send any status; a new work order is always Draft.
		self.status = WorkOrderStatus.DRAFT
		if not self.labor_rate:
			self.labor_rate = frappe.db.get_single_value(MAINTENANCE_SETTINGS, "default_labor_rate") or 0
		self.set_default_technician()

	def set_default_technician(self):
		"""EX04: a NEW work order without a technician gets the category's default technician.

		before_insert (not validate) on purpose: the default applies once, when the work order
		is created. Later saves must never overwrite a technician a manager chose or removed.
		"""
		if self.assigned_technician:
			return  # an explicit choice always wins

		# machine may still be empty here: it is fetched from the request during validate().
		machine = self.machine or (
			self.maintenance_request
			and frappe.db.get_value(MAINTENANCE_REQUEST, self.maintenance_request, "machine")
		)
		category = machine and frappe.db.get_value(MACHINE, machine, "machine_category")
		default = category and frappe.db.get_value(MACHINE_CATEGORY, category, "default_technician")

		# The default may have been disabled after it was chosen. Skipping it keeps work order
		# creation working; validate_assigned_technician() would otherwise reject the document.
		if default and is_active_technician(default):
			self.assigned_technician = default

	def validate(self):
		self.validate_maintenance_request()
		self.validate_machine()
		self.validate_duplicate_work_order()
		self.validate_status_change()
		self.validate_assigned_technician()
		self.set_execution_timestamps()
		self.validate_dates()
		self.validate_no_overlapping_work_order()
		self.validate_parts()
		set_unit_costs_from_master(self)
		calculate_maintenance_cost(self)

	def before_save(self):
		self.work_order_number = self.name

	def on_update(self):
		# on_update runs after the row is written (and also during submit, before on_submit).
		# Use it for consequences of a change; has_value_changed() compares with the
		# version that was loaded before this save.
		if self.has_value_changed("status") and self.status == WorkOrderStatus.IN_PROGRESS:
			frappe.get_doc(MACHINE, self.machine).mark_under_maintenance()

		# Notify the technician when the work is released to them, and when somebody else
		# takes over an Open or In Progress work order (EX09: reassignment).
		released = self.status == WorkOrderStatus.OPEN and self.has_value_changed("status")
		reassigned = self.status in (
			WorkOrderStatus.OPEN,
			WorkOrderStatus.IN_PROGRESS,
		) and self.has_value_changed("assigned_technician")
		if self.assigned_technician and (released or reassigned):
			frappe.enqueue(
				"factory_training.maintenance_management.jobs.notifications.notify_technician_assignment",
				queue="short",
				enqueue_after_commit=True,
				work_order_name=self.name,
				assigned_by=frappe.session.user,
			)

	def before_submit(self):
		# Submitting a work order means "the work is done". Check the completion rules here
		# rather than in validate(): they only apply at this moment of the lifecycle.
		self.validate_completion_requirements()

	def on_submit(self):
		frappe.get_doc(MACHINE, self.machine).record_completed_maintenance(
			self.actual_end_date, finished_work_order=self.name
		)
		self.queue_machine_cost_update()

	def before_cancel(self):
		if not (self.cancellation_reason or "").strip():
			frappe.throw(
				_("Enter a Cancellation Reason (and click Update) before cancelling a completed work order."),
				title=_("Cancellation Reason Required"),
			)
		self.status = WorkOrderStatus.CANCELLED

	def on_cancel(self):
		# The cancelled work must no longer count as the machine's last maintenance.
		frappe.get_doc(MACHINE, self.machine).recalculate_maintenance_dates()
		self.queue_machine_cost_update()

	def queue_machine_cost_update(self):
		# Only completed work counts, so only submit and cancel change the total.
		# enqueue_after_commit=True: the job is queued only if this transaction commits, and it
		# then reads the committed work order. The sum over the machine's whole history can be
		# slow, so it does not belong in the technician's "Complete" request.
		frappe.enqueue(
			"factory_training.maintenance_management.jobs.machine_costs.update_machine_total_cost",
			queue="short",
			enqueue_after_commit=True,
			machine=self.machine,
		)

	# ------------------------------------------------------------------ validations
	def validate_maintenance_request(self):
		if not self.maintenance_request:
			if self.maintenance_type == MaintenanceType.CORRECTIVE:
				frappe.throw(
					_("A Corrective work order must be linked to an approved Maintenance Request."),
					title=_("Maintenance Request Required"),
				)
			return

		if not (self.is_new() or self.has_value_changed("maintenance_request")):
			return

		request = frappe.db.get_value(
			MAINTENANCE_REQUEST,
			self.maintenance_request,
			["status", "docstatus", "machine"],
			as_dict=True,
		)
		if not request or request.docstatus != 1 or request.status != RequestStatus.APPROVED:
			frappe.throw(
				_("Maintenance Request {0} must be Approved before a work order can be created.").format(
					frappe.bold(self.maintenance_request)
				),
				title=_("Request Not Approved"),
			)

		if not self.machine:
			self.machine = request.machine
		elif self.machine != request.machine:
			frappe.throw(
				_("Machine {0} does not match the machine of Maintenance Request {1} ({2}).").format(
					frappe.bold(self.machine),
					frappe.bold(self.maintenance_request),
					frappe.bold(request.machine),
				),
				title=_("Machine Mismatch"),
			)

	def validate_machine(self):
		if not (self.is_new() or self.has_value_changed("machine")):
			return
		machine_status = frappe.db.get_value(MACHINE, self.machine, "status")
		if machine_status in MachineStatus.NOT_SERVICEABLE:
			frappe.throw(
				_("Machine {0} is {1}. Work orders cannot be planned for it.").format(
					frappe.bold(self.machine), _(machine_status)
				),
				exc=MachineNotServiceableError,
			)

	def validate_duplicate_work_order(self):
		"""One approved request -> at most one work order that is not cancelled."""
		if not self.maintenance_request:
			return
		existing = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			{
				"maintenance_request": self.maintenance_request,
				"docstatus": ["<", 2],
				"name": ["!=", self.name],
			},
			"name",
		)
		if existing:
			frappe.throw(
				_("Work order {0} already exists for Maintenance Request {1}.").format(
					frappe.bold(existing), frappe.bold(self.maintenance_request)
				),
				exc=DuplicateWorkOrderError,
				title=_("Duplicate Work Order"),
			)

	def validate_status_change(self):
		previous = self.get_doc_before_save()
		old_status = previous.status if previous else None

		if old_status and old_status != self.status and self.status not in ALLOWED_TRANSITIONS[old_status]:
			frappe.throw(
				_("Work Order cannot change from {0} to {1}.").format(
					frappe.bold(_(old_status)), frappe.bold(_(self.status))
				),
				exc=InvalidStatusTransitionError,
				title=_("Invalid Status Change"),
			)

		# Blocks shortcuts such as saving {"status": "Completed"} without submitting, or
		# calling submit() on an Open work order (which would skip "In Progress").
		expected_docstatus = STATUS_DOCSTATUS[self.status]
		if self.docstatus != expected_docstatus:
			frappe.throw(
				_(
					"Status {0} requires document status {1}. Use the workflow actions to change status."
				).format(frappe.bold(_(self.status)), expected_docstatus),
				exc=InvalidStatusTransitionError,
				title=_("Invalid Status Change"),
			)

	def validate_assigned_technician(self):
		if not self.assigned_technician:
			if self.status != WorkOrderStatus.DRAFT:
				frappe.throw(
					_("Assign a technician before releasing the work order."),
					exc=InvalidTechnicianError,
					title=_("Technician Required"),
				)
			return

		if not (self.has_value_changed("assigned_technician") or self.has_value_changed("status")):
			return

		enabled = frappe.db.get_value("User", self.assigned_technician, "enabled")
		if not enabled or Role.TECHNICIAN not in frappe.get_roles(self.assigned_technician):
			frappe.throw(
				_("{0} is not an enabled user with the role {1}.").format(
					frappe.bold(self.assigned_technician), frappe.bold(_(Role.TECHNICIAN))
				),
				exc=InvalidTechnicianError,
				title=_("Invalid Technician"),
			)

	def set_execution_timestamps(self):
		# Defaults that make the Desk workflow buttons usable without extra typing.
		# They live in the controller (not only in the API service) so that *every* way of
		# starting/completing work sets them.
		if (
			self.status in (WorkOrderStatus.IN_PROGRESS, WorkOrderStatus.COMPLETED)
			and not self.actual_start_date
		):
			self.actual_start_date = now_datetime()
		if self.status == WorkOrderStatus.COMPLETED and not self.actual_end_date:
			self.actual_end_date = now_datetime()

	def validate_dates(self):
		if (
			self.planned_start_date
			and self.planned_end_date
			and getdate(self.planned_end_date) < getdate(self.planned_start_date)
		):
			frappe.throw(
				_("Planned End Date cannot be before Planned Start Date."), title=_("Invalid Date Range")
			)

		now = now_datetime()
		start = get_datetime(self.actual_start_date) if self.actual_start_date else None
		end = get_datetime(self.actual_end_date) if self.actual_end_date else None

		if end and not start:
			frappe.throw(_("Actual End Date requires an Actual Start Date."), title=_("Invalid Date Range"))
		if start and start > now:
			frappe.throw(_("Actual Start Date cannot be in the future."), title=_("Invalid Date"))
		if end and end > now:
			frappe.throw(_("Actual End Date cannot be in the future."), title=_("Invalid Date"))
		if start and end and end < start:
			frappe.throw(
				_("Actual End Date cannot be before Actual Start Date."), title=_("Invalid Date Range")
			)

	def validate_no_overlapping_work_order(self):
		"""One machine can only be serviced by one active work order at a time."""
		if not (self.planned_start_date and self.planned_end_date):
			return
		if not self.is_new() and not any(
			self.has_value_changed(field) for field in ("machine", "planned_start_date", "planned_end_date")
		):
			return

		# Two managers saving at the same moment would both pass the check below. Locking the
		# machine row (SELECT ... FOR UPDATE) makes the second transaction wait until the first
		# one commits, so it sees the first work order. Lock only when a check is needed.
		frappe.db.get_value(MACHINE, self.machine, "name", for_update=True)

		WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
		conflict = (
			frappe.qb.from_(WorkOrder)
			.select(WorkOrder.name, WorkOrder.planned_start_date, WorkOrder.planned_end_date)
			.where(WorkOrder.machine == self.machine)
			.where(WorkOrder.name != self.name)
			.where(WorkOrder.docstatus == 0)
			.where(WorkOrder.status.isin(WorkOrderStatus.ACTIVE))
			# inclusive ranges overlap when: other.start <= self.end AND other.end >= self.start
			.where(WorkOrder.planned_start_date <= self.planned_end_date)
			.where(WorkOrder.planned_end_date >= self.planned_start_date)
			.limit(1)
			.run(as_dict=True)
		)
		if conflict:
			other = conflict[0]
			frappe.throw(
				_("Machine {0} is already planned for work order {1} from {2} to {3}.").format(
					frappe.bold(self.machine),
					frappe.bold(other.name),
					frappe.format(other.planned_start_date, "Date"),
					frappe.format(other.planned_end_date, "Date"),
				),
				exc=OverlappingWorkOrderError,
				title=_("Overlapping Work Order"),
			)

	def validate_parts(self):
		for row in self.get("parts"):
			# non_negative=1 in the child DocType already rejects negative numbers;
			# zero is a business rule the framework cannot know.
			if flt(row.quantity) <= 0:
				frappe.throw(
					_("Row #{0}: Quantity for Spare Part {1} must be greater than zero.").format(
						row.idx, frappe.bold(row.spare_part)
					),
					title=_("Invalid Quantity"),
				)

	def validate_completion_requirements(self):
		missing = []
		if not self.assigned_technician:
			missing.append(_("Assigned Technician"))
		if not (self.findings or "").strip():
			missing.append(_("Findings"))
		if not (self.solution or "").strip():
			missing.append(_("Solution"))
		if flt(self.labor_hours) <= 0:
			missing.append(_("Labor Hours (greater than zero)"))
		if not self.actual_start_date:
			missing.append(_("Actual Start Date"))
		if not self.actual_end_date:
			missing.append(_("Actual End Date"))

		# EX05: every mandatory checklist item must be done. Collected into the same list, so
		# the technician sees ALL missing information in one message.
		open_items = [row.item for row in self.get("checklist") if row.is_mandatory and not row.is_done]
		if open_items:
			missing.append(_("Checklist: {0}").format(", ".join(open_items)))

		if missing:
			frappe.throw(
				_("The work order cannot be completed. Missing: {0}").format(", ".join(missing)),
				exc=IncompleteWorkOrderError,
				title=_("Incomplete Work Order"),
			)
