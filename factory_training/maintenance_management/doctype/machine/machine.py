# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Machine DocType.

A *controller* is the Python class Frappe uses for every Machine document. Frappe calls
its methods ("controller hooks") at fixed points of the document lifecycle:

    insert():  before_insert -> (name is assigned) -> validate -> before_save -> [DB INSERT]
               -> after_insert -> on_update
    save():    validate -> before_save -> [DB UPDATE] -> on_update

Lesson 03 (docs/exercises/lesson_03.md) walks through this file.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate, today

from factory_training.maintenance_management.constants import (
	MACHINE_CATEGORY,
	MAINTENANCE_WORK_ORDER,
	MachineStatus,
	WorkOrderStatus,
)
from factory_training.maintenance_management.utils import normalize_code, validate_code


class Machine(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		description: DF.Text | None
		installation_date: DF.Date | None
		last_maintenance_date: DF.Date | None
		location: DF.Link | None
		machine_category: DF.Link | None
		machine_code: DF.Data
		machine_name: DF.Data
		manufacturer: DF.Data | None
		model: DF.Data | None
		next_maintenance_date: DF.Date | None
		serial_number: DF.Data | None
		status: DF.Literal["Active", "Under Maintenance", "Inactive", "Retired"]
		total_maintenance_cost: DF.Currency
		warranty_expiry_date: DF.Date | None
	# end: auto-generated types

	def before_insert(self):
		# The document name is taken from machine_code (autoname = "field:machine_code").
		# Frappe assigns the name *after* before_insert and *before* validate, so the code
		# must be normalised here. In validate() it would already be too late: the name
		# " cnc-001" would have been created with the wrong spelling.
		self.machine_code = normalize_code(self.machine_code)

	def validate(self):
		# validate() runs on every insert and every save. Put rules here that must hold
		# no matter who changes the document (Desk form, REST API, Data Import, a script).
		validate_code(self.machine_code, "Machine Code")
		self.machine_name = (self.machine_name or "").strip()
		self.validate_dates()
		self.validate_status_change()

	def validate_dates(self):
		current_date = getdate(today())
		installation = getdate(self.installation_date) if self.installation_date else None
		last = getdate(self.last_maintenance_date) if self.last_maintenance_date else None
		next_date = getdate(self.next_maintenance_date) if self.next_maintenance_date else None

		if installation and installation > current_date:
			frappe.throw(_("Installation Date cannot be in the future."), title=_("Invalid Date"))

		if last and last > current_date:
			frappe.throw(_("Last Maintenance Date cannot be in the future."), title=_("Invalid Date"))

		if installation and last and last < installation:
			frappe.throw(
				_("Last Maintenance Date cannot be before the Installation Date."), title=_("Invalid Date")
			)

		if installation and next_date and next_date < installation:
			frappe.throw(
				_("Next Maintenance Date cannot be before the Installation Date."), title=_("Invalid Date")
			)

		if last and next_date and next_date <= last:
			frappe.throw(
				_("Next Maintenance Date must be after the Last Maintenance Date."), title=_("Invalid Date")
			)

		# EX02: a warranty starts when the machine is installed, so it cannot end before that.
		# An expired warranty (in the past) is normal data and therefore allowed.
		warranty = getdate(self.warranty_expiry_date) if self.warranty_expiry_date else None
		if installation and warranty and warranty < installation:
			frappe.throw(
				_("Warranty Expiry Date cannot be before the Installation Date."), title=_("Invalid Date")
			)

	def validate_status_change(self):
		"""A machine with planned or running work cannot be taken out of service."""
		if self.is_new() or not self.has_value_changed("status"):
			return
		if self.status not in MachineStatus.NOT_SERVICEABLE:
			return

		active_work_order = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			{"machine": self.name, "status": ["in", WorkOrderStatus.ACTIVE], "docstatus": 0},
			"name",
		)
		if active_work_order:
			frappe.throw(
				_("Machine {0} cannot be set to {1} because work order {2} is not finished.").format(
					frappe.bold(self.name), frappe.bold(_(self.status)), frappe.bold(active_work_order)
				),
				title=_("Machine Has Open Work"),
			)

	# ------------------------------------------------------------------ business methods
	# The methods below are called by the Maintenance Work Order controller. The Machine owns
	# its own data, so the rules for *how* a machine's dates and status change live here,
	# not in the work order. (A work order only says "maintenance was completed today".)

	def mark_under_maintenance(self):
		if self.status in MachineStatus.NOT_SERVICEABLE:
			return
		self.status = MachineStatus.UNDER_MAINTENANCE
		self._save_as_system()

	def record_completed_maintenance(self, completed_on, *, finished_work_order: str | None = None):
		"""Update the maintenance dates after a work order was completed."""
		self.last_maintenance_date = getdate(completed_on)
		self.next_maintenance_date = self._calculate_next_maintenance_date()

		if self.status == MachineStatus.UNDER_MAINTENANCE and not self._has_other_running_work(
			finished_work_order
		):
			self.status = MachineStatus.ACTIVE
		self._save_as_system()

	def recalculate_maintenance_dates(self):
		"""Rebuild last/next maintenance dates from the completed work orders that still count.

		Called after a completed work order is cancelled: the cancelled work must no longer
		count as "the last maintenance".
		"""
		latest_end = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			{"machine": self.name, "docstatus": 1},
			"actual_end_date",
			order_by="actual_end_date desc",
		)
		self.last_maintenance_date = getdate(latest_end) if latest_end else None
		self.next_maintenance_date = self._calculate_next_maintenance_date()
		self._save_as_system()

	# ------------------------------------------------------------------ helpers
	def _calculate_next_maintenance_date(self):
		interval_days = 0
		if self.machine_category:
			interval_days = frappe.db.get_value(
				MACHINE_CATEGORY, self.machine_category, "maintenance_interval_days"
			)

		if self.last_maintenance_date and interval_days:
			return add_days(self.last_maintenance_date, interval_days)

		# No automatic schedule. Keep a manually planned date only if it is still in the future
		# relative to the last maintenance, otherwise it would fail validate_dates().
		if self.next_maintenance_date and (
			not self.last_maintenance_date
			or getdate(self.next_maintenance_date) > getdate(self.last_maintenance_date)
		):
			return self.next_maintenance_date
		return None

	def _has_other_running_work(self, exclude_work_order: str | None) -> bool:
		filters = {"machine": self.name, "status": WorkOrderStatus.IN_PROGRESS, "docstatus": 0}
		if exclude_work_order:
			filters["name"] = ["!=", exclude_work_order]
		return bool(frappe.db.exists(MAINTENANCE_WORK_ORDER, filters))

	def _save_as_system(self):
		# The user who completes a work order (a technician) has no write permission on
		# Machine — and should not have it. The *system* updates the machine as a consequence
		# of a permitted action, so permissions are skipped deliberately and only here.
		# validate() still runs, so the machine's own rules are still enforced.
		self.flags.ignore_permissions = True
		self.save()
