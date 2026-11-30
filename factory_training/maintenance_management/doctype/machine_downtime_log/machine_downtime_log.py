# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

"""Controller for the Machine Downtime Log DocType (EX03).

One record = one period in which a machine could not produce.
duration_hours is a *derived* value: the server always calculates it from the start and end
time, so a wrong number typed by a user (or sent by an API client) can never be stored.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, now_datetime


class MachineDowntimeLog(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		downtime_end: DF.Datetime | None
		downtime_start: DF.Datetime
		duration_hours: DF.Float
		machine: DF.Link
		machine_name: DF.Data | None
		naming_series: DF.Literal["DTL-.YYYY.-"]
		reason: DF.Literal["Breakdown", "Planned Maintenance", "Waiting for Parts", "Power Failure", "Other"]
		remarks: DF.SmallText | None
	# end: auto-generated types

	def validate(self):
		self.validate_times()
		self.duration_hours = calculate_duration_hours(self.downtime_start, self.downtime_end)

	def validate_times(self):
		# validate() runs before Frappe's mandatory check, so downtime_start may still be empty
		# here: guard against None instead of assuming the value exists.
		now = now_datetime()
		start = get_datetime(self.downtime_start) if self.downtime_start else None
		end = get_datetime(self.downtime_end) if self.downtime_end else None

		if start and start > now:
			frappe.throw(_("Downtime Start cannot be in the future."), title=_("Invalid Time"))
		if end and end > now:
			frappe.throw(_("Downtime End cannot be in the future."), title=_("Invalid Time"))
		if start and end and end < start:
			frappe.throw(_("Downtime End cannot be before Downtime Start."), title=_("Invalid Time Range"))


def calculate_duration_hours(start, end) -> float:
	"""Hours between start and end, rounded to 2 decimals. 0 while the downtime is ongoing."""
	if not (start and end):
		return 0
	seconds = (get_datetime(end) - get_datetime(start)).total_seconds()
	return flt(seconds / 3600, 2)
