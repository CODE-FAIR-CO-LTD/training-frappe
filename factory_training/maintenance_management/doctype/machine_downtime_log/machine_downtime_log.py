# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

# import frappe
import frappe
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, now_datetime, time_diff_in_seconds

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
		self.validate_datetimes()
		self.calculate_duration()

	def _normalize_datetime(self, value):
		dt = get_datetime(value)
		current_dt = now_datetime()
		if dt.tzinfo and current_dt.tzinfo:
			return dt.astimezone(current_dt.tzinfo)
		if dt.tzinfo and not current_dt.tzinfo:
			return dt.replace(tzinfo=None)
		if not dt.tzinfo and current_dt.tzinfo:
			return dt.replace(tzinfo=current_dt.tzinfo)
		return dt

	def validate_datetimes(self):
		current_dt = now_datetime()
		start_dt = self._normalize_datetime(self.downtime_start) if self.downtime_start else None
		end_dt = self._normalize_datetime(self.downtime_end) if self.downtime_end else None

		if start_dt and start_dt > current_dt:
			frappe.throw("Downtime Start cannot be in the future.")

		if end_dt:
			if end_dt > current_dt:
				frappe.throw("Downtime End cannot be in the future.")
			if start_dt and end_dt < start_dt:
				frappe.throw("Downtime End cannot be before Downtime Start.")

	def calculate_duration(self):
		if not self.downtime_start or not self.downtime_end:
			self.duration_hours = 0
			return

		start_dt = get_datetime(self.downtime_start)
		end_dt = get_datetime(self.downtime_end)
		seconds = time_diff_in_seconds(end_dt, start_dt)
		self.duration_hours = flt(seconds / 3600, 2)
