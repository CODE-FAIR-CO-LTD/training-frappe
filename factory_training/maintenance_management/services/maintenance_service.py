"""Business operations ("use cases") for maintenance management.

Layer responsibilities (see docs/ARCHITECTURE.md):

    api/*.py          HTTP boundary: parse input, call ONE service function, shape the response
    services/*.py     a business action: load documents, check action-level permission,
                      change documents through the ORM, run workflow transitions
    doctype/*/*.py    rules that must ALWAYS hold, however the document is changed

A service function:

1. loads the documents it needs,
2. checks the permission for *this action* (on top of Role Permissions),
3. changes documents only through the ORM (``doc.save()``, ``apply_workflow``), so every
   controller validation still runs — services never bypass controllers,
4. returns the resulting document. It never calls ``frappe.db.commit()``: Frappe commits at
   the end of a successful HTTP request or background job, and rolls back on any exception.

Idempotency: calling an action twice must not do the work twice. "Approve" on an already
approved request returns the request unchanged instead of failing or approving again. This
matters because users double-click and networks retry requests.
"""

from functools import wraps

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.workflow import apply_workflow
from frappe.utils import strip_html

from factory_training.maintenance_management.constants import (
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	MaintenanceType,
	RequestAction,
	RequestStatus,
	WorkOrderAction,
	WorkOrderStatus,
)
from factory_training.maintenance_management.exceptions import InvalidStatusTransitionError

logger = frappe.logger("factory_training")


def atomic(fn):
	"""Make a service function all-or-nothing with a database savepoint.

	Most actions write more than once (save a comment, then run the workflow transition).
	In an HTTP request Frappe rolls back the whole transaction when an exception escapes,
	so a half-finished action is never committed. But a caller that *catches* the exception
	and carries on — a loop over many documents, a background job, a test — would keep the
	first write. The savepoint undoes only this function's writes, then re-raises.

	Do not call frappe.db.commit() inside a service: the caller owns the transaction.
	"""

	@wraps(fn)
	def wrapper(*args, **kwargs):
		savepoint = f"{fn.__name__}_{frappe.generate_hash(length=6)}"
		frappe.db.savepoint(savepoint)
		try:
			result = fn(*args, **kwargs)
		except Exception:
			frappe.db.rollback(save_point=savepoint)
			raise
		frappe.db.release_savepoint(savepoint)
		return result

	return wrapper


# =========================================================================== Requests
@atomic
def create_maintenance_request(
	*,
	machine: str,
	problem_description: str,
	priority: str = "Medium",
	request_date: str | None = None,
	send_for_review: bool = True,
) -> Document:
	"""Report a machine problem. By default the request goes straight to review (Open)."""
	doc = frappe.new_doc(MAINTENANCE_REQUEST)
	doc.update(
		{
			"machine": machine,
			"problem_description": problem_description,
			"priority": priority,
		}
	)
	if request_date:
		doc.request_date = request_date

	doc.insert()  # checks "create" permission and runs before_insert/validate

	if send_for_review:
		doc = apply_workflow(doc, RequestAction.SEND_FOR_REVIEW)

	logger.info(f"Maintenance Request {doc.name} created by {frappe.session.user}")
	return doc


@atomic
def approve_maintenance_request(request_name: str, review_comment: str | None = None) -> Document:
	doc = _get_for_action(MAINTENANCE_REQUEST, request_name, "submit")
	if doc.status == RequestStatus.APPROVED:
		return doc  # idempotent

	_ensure_status(doc, RequestStatus.OPEN, _("approve"))
	_save_field_if_given(doc, "review_comment", review_comment)
	doc = apply_workflow(doc, RequestAction.APPROVE)

	logger.info(f"Maintenance Request {doc.name} approved by {frappe.session.user}")
	return doc


@atomic
def reject_maintenance_request(request_name: str, review_comment: str) -> Document:
	doc = _get_for_action(MAINTENANCE_REQUEST, request_name, "submit")
	if doc.status == RequestStatus.REJECTED:
		return doc  # idempotent

	_ensure_status(doc, RequestStatus.OPEN, _("reject"))
	# The "comment is required when rejecting" rule lives in the controller (before_submit),
	# so it also applies to the Desk "Reject" button. The service only passes the value on.
	_save_field_if_given(doc, "review_comment", review_comment)
	doc = apply_workflow(doc, RequestAction.REJECT)

	logger.info(f"Maintenance Request {doc.name} rejected by {frappe.session.user}")
	return doc


@atomic
def request_more_info(request_name: str, review_comment: str) -> Document:
	"""EX11: send an Open request back to the requester (Open -> Draft) with a question."""
	# Same permission as approving/rejecting: only reviewers (managers) may do this.
	doc = _get_for_action(MAINTENANCE_REQUEST, request_name, "submit")
	if doc.status == RequestStatus.DRAFT:
		return doc  # idempotent: already with the requester

	_ensure_status(doc, RequestStatus.OPEN, _("send back"))
	# apply_workflow() reloads the document, so the comment must be saved first. The
	# "comment required" rule itself is checked by the controller during the transition.
	_save_field_if_given(doc, "review_comment", review_comment)
	doc = apply_workflow(doc, RequestAction.REQUEST_MORE_INFO)

	logger.info(f"Maintenance Request {doc.name} sent back to the requester by {frappe.session.user}")
	return doc


# =========================================================================== Work orders
@atomic
def create_work_order(
	*,
	maintenance_request: str,
	assigned_technician: str | None = None,
	planned_start_date: str | None = None,
	planned_end_date: str | None = None,
	work_description: str | None = None,
	maintenance_type: str = MaintenanceType.CORRECTIVE,
) -> tuple[Document, bool]:
	"""Create the work order for an approved request. Returns ``(work_order, created)``.

	Concurrency: two managers (or one double-click) may call this at the same moment.
	``for_update=True`` locks the request row until the transaction ends, so the second call
	waits, then finds the work order created by the first call and returns it
	(``created=False``) instead of creating a duplicate.
	"""
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "create", throw=True)

	locked = frappe.db.get_value(MAINTENANCE_REQUEST, maintenance_request, "name", for_update=True)
	if not locked:
		frappe.throw(
			_("Maintenance Request {0} not found.").format(frappe.bold(maintenance_request)),
			frappe.DoesNotExistError,
		)
	frappe.get_doc(MAINTENANCE_REQUEST, maintenance_request).check_permission("read")

	existing = frappe.db.get_value(
		MAINTENANCE_WORK_ORDER,
		{"maintenance_request": maintenance_request, "docstatus": ["<", 2]},
		"name",
	)
	if existing:
		return frappe.get_doc(MAINTENANCE_WORK_ORDER, existing), False  # idempotent

	work_order = frappe.new_doc(MAINTENANCE_WORK_ORDER)
	work_order.update(
		{
			"maintenance_request": maintenance_request,
			"maintenance_type": maintenance_type,
			"planned_start_date": planned_start_date,
			"planned_end_date": planned_end_date,
			"work_description": work_description,
		}
	)
	work_order.insert()
	logger.info(f"Work Order {work_order.name} created for {maintenance_request} by {frappe.session.user}")

	if assigned_technician:
		work_order = assign_technician(work_order.name, assigned_technician)

	return work_order, True


@atomic
def assign_technician(work_order_name: str, technician: str) -> Document:
	"""Assign (or re-assign) a technician and release the work order to them (Draft -> Open)."""
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "write")

	# assigned_technician is a permlevel 1 field. Without permlevel 1 write access Frappe would
	# *silently* reset the value on save; an explicit check gives the caller a clear error.
	if not work_order.has_permlevel_access_to("assigned_technician", permission_type="write"):
		frappe.throw(_("Only a Maintenance Manager can assign technicians."), frappe.PermissionError)

	if work_order.status not in (WorkOrderStatus.DRAFT, WorkOrderStatus.OPEN):
		frappe.throw(
			_(
				"A technician can only be assigned while the work order is Draft or Open (current: {0})."
			).format(_(work_order.status)),
			exc=InvalidStatusTransitionError,
		)

	if work_order.assigned_technician != technician:
		work_order.assigned_technician = technician
		work_order.save()  # validate_assigned_technician() checks the user and role

	if work_order.status == WorkOrderStatus.DRAFT:
		work_order = apply_workflow(work_order, WorkOrderAction.RELEASE)

	return work_order


@atomic
def reassign_technician(work_order_name: str, technician: str, reason: str) -> Document:
	"""EX09: hand an Open or In Progress work order over to another technician.

	Different from assign_technician(): the work may already be running, so the reason is
	required and recorded for the audit trail (who changed what, and why).
	"""
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "write")

	# Same rule as assign_technician(): assigned_technician is a permlevel 1 field.
	if not work_order.has_permlevel_access_to("assigned_technician", permission_type="write"):
		frappe.throw(_("Only a Maintenance Manager can reassign technicians."), frappe.PermissionError)

	if work_order.status not in (WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS):
		frappe.throw(
			_("Only Open or In Progress work orders can be reassigned (current: {0}).").format(
				_(work_order.status)
			),
			exc=InvalidStatusTransitionError,
		)

	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Please give a reason for the reassignment."), frappe.ValidationError)

	previous = work_order.assigned_technician
	if previous == technician:
		return work_order  # idempotent: nothing to change, nothing to record

	work_order.assigned_technician = technician
	work_order.save()  # the controller validates the technician and queues the notification

	work_order.add_comment(
		"Info",
		_("Technician changed from {0} to {1}. Reason: {2}").format(previous, technician, reason),
	)
	logger.info(
		f"Work Order {work_order.name} reassigned from {previous} to {technician} by {frappe.session.user}"
	)
	return work_order


@atomic
def start_maintenance(work_order_name: str, actual_start_date: str | None = None) -> Document:
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "write")
	if work_order.status == WorkOrderStatus.IN_PROGRESS:
		return work_order  # idempotent

	_ensure_status(work_order, WorkOrderStatus.OPEN, _("start"))
	_save_field_if_given(work_order, "actual_start_date", actual_start_date)
	return apply_workflow(work_order, WorkOrderAction.START)


@atomic
def complete_maintenance(
	work_order_name: str,
	*,
	findings: str,
	solution: str,
	labor_hours: float,
	actual_end_date: str | None = None,
	parts: list[dict] | None = None,
) -> Document:
	"""Record the result of the work and submit the work order (In Progress -> Completed).

	``parts`` are *added* to the parts already recorded on the work order:
	``[{"spare_part": "BRG-6205", "quantity": 2}, ...]``.

	Transaction handling: this action writes twice (save the technician's data, then
	submit). ``@atomic`` guarantees that a failed submit also undoes the first save.
	"""
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "write")
	if work_order.status == WorkOrderStatus.COMPLETED:
		return work_order  # idempotent

	_ensure_status(work_order, WorkOrderStatus.IN_PROGRESS, _("complete"))

	work_order.findings = findings
	work_order.solution = solution
	work_order.labor_hours = labor_hours
	if actual_end_date:
		work_order.actual_end_date = actual_end_date
	for part in parts or []:
		work_order.append("parts", {"spare_part": part.get("spare_part"), "quantity": part.get("quantity")})
	work_order.save()

	# before_submit() checks the completion rules; on_submit() updates the Machine.
	# If it fails, @atomic also undoes the save() above.
	work_order = apply_workflow(work_order, WorkOrderAction.COMPLETE)

	logger.info(f"Work Order {work_order.name} completed by {frappe.session.user}")
	return work_order


@atomic
def cancel_work_order(work_order_name: str, reason: str) -> Document:
	"""Cancel a COMPLETED work order (Completed -> Cancelled) with a reason. Idempotent.

	Order of checks matters:
	1. permission first — an unauthorised caller must never learn "already cancelled";
	2. idempotency — a repeated request returns the current state and writes nothing;
	3. state — only Completed work can be cancelled (unfinished work is deleted instead);
	4. save the reason (allow_on_submit field), THEN run the workflow action, because
	   apply_workflow() reloads the document from the database.
	The "reason is required" rule stays in before_cancel(); @atomic undoes the reason save
	if the cancellation fails.
	"""
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "cancel")
	if work_order.status == WorkOrderStatus.CANCELLED:
		return work_order  # idempotent

	if work_order.status != WorkOrderStatus.COMPLETED:
		frappe.throw(
			_(
				"Only Completed work orders can be cancelled (current: {0}). "
				"A work order that was not completed can be deleted instead."
			).format(_(work_order.status)),
			exc=InvalidStatusTransitionError,
			title=_("Invalid Status"),
		)

	_save_field_if_given(work_order, "cancellation_reason", reason)
	work_order = apply_workflow(work_order, WorkOrderAction.CANCEL)

	logger.info(f"Work Order {work_order.name} cancelled by {frappe.session.user}")
	return work_order


BULK_ASSIGN_LIMIT = 50


def bulk_assign_technician(work_order_names: list[str], technician: str) -> list[dict]:
	"""Assign one technician to many work orders. Partial success, one savepoint per item.

	NOT @atomic: one failing item must not undo the items that succeeded. Each item calls
	assign_technician(), which is @atomic itself — that savepoint undoes exactly the failed
	item's writes (e.g. technician saved, then the release failed).
	"""
	# Request-level checks: fail fast, before any item is touched.
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "create", throw=True)  # planners only
	names = list(dict.fromkeys(work_order_names or []))  # unique, keep order
	if not names:
		frappe.throw(_("Select at least one work order."), frappe.ValidationError)
	if len(names) > BULK_ASSIGN_LIMIT:
		frappe.throw(
			_("At most {0} work orders can be assigned at once.").format(BULK_ASSIGN_LIMIT),
			frappe.ValidationError,
		)

	results = []
	for name in names:
		messages_before = len(frappe.local.message_log)
		try:
			work_order = assign_technician(name, technician)
		except Exception as error:
			# frappe.throw() also queued a message for the browser. The error is reported in the
			# result instead, so remove it: otherwise a successful request shows red pop-ups.
			del frappe.local.message_log[messages_before:]
			if not isinstance(error, frappe.ValidationError | frappe.PermissionError):
				# Not a business rule -> probably a bug: keep the traceback for developers.
				frappe.log_error(
					title=f"Bulk assign failed for {name}",
					reference_doctype=MAINTENANCE_WORK_ORDER,
					reference_name=name,
				)
			results.append(
				{
					"work_order": name,
					"ok": False,
					"status": frappe.db.get_value(MAINTENANCE_WORK_ORDER, name, "status"),
					"error": strip_html(str(error)) or error.__class__.__name__,
				}
			)
		else:
			results.append({"work_order": name, "ok": True, "status": work_order.status, "error": None})
	return results


# =========================================================================== helpers
def _get_for_action(doctype: str, name: str, ptype: str) -> Document:
	"""Load a document and require permission ``ptype`` on it.

	Checked *before* the idempotency shortcut, so an unauthorised user always gets a
	PermissionError, even for an action that has already been done.
	"""
	doc = frappe.get_doc(doctype, name)
	doc.check_permission(ptype)
	return doc


def _ensure_status(doc: Document, expected: str, action_label: str) -> None:
	if doc.status != expected:
		frappe.throw(
			_("Cannot {0} {1} {2}: status is {3}, expected {4}.").format(
				action_label, _(doc.doctype), frappe.bold(doc.name), frappe.bold(_(doc.status)), _(expected)
			),
			exc=InvalidStatusTransitionError,
			title=_("Invalid Status"),
		)


def _save_field_if_given(doc: Document, fieldname: str, value) -> None:
	# apply_workflow() reloads the document from the database, so in-memory changes made
	# before it would be lost. Save them first.
	if value is not None and doc.get(fieldname) != value:
		doc.set(fieldname, value)
		doc.save()
