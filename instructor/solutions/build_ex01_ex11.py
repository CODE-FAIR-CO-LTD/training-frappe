#!/usr/bin/env python3
"""Rebuild the reference solutions for EX02-EX11 from the CURRENT baseline.

    python3 instructor/solutions/build_ex01_ex11.py            # all exercises
    python3 instructor/solutions/build_ex01_ex11.py ex05 ex09  # some of them

For every exercise this writes

    instructor/solutions/exNN/files/<repo-relative path>   FULL replacement files
    instructor/solutions/exNN/solution.patch                the same change as a git patch

Why a builder instead of hand-written copies?
    The baseline application keeps evolving. Each solution is described as a list of small,
    precise edits ("replace this exact block with that one") that are applied to the files as
    they are *today*. If an anchor no longer matches, the script stops with a clear message
    instead of silently producing a solution that would revert somebody else's change.

Every solution is independent: it is based on the baseline, never on another exercise.

Apply one solution to a scratch copy (never to the main branch):
    git switch -c try/ex05 && git apply instructor/solutions/ex05/solution.patch
or copy the files:
    cp -R instructor/solutions/ex05/files/. .
then `bench --site ft-test.localhost migrate` (new fields / DocTypes / fixtures),
restart the workers, and run the exercise test (see the SOLUTION.md of the exercise).

Only the Python standard library is used: run it with any Python 3.10+. If `ruff` is
available (`ruff` on PATH, or `uv tool run ruff`), Python files are formatted with the app's
ruff configuration, exactly as `ruff format` would format them inside the repository.
"""

import datetime
import difflib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SOLUTIONS = REPO / "instructor" / "solutions"
DT = "factory_training/maintenance_management/doctype"
WO_PY = f"{DT}/maintenance_work_order/maintenance_work_order.py"
WO_JSON = f"{DT}/maintenance_work_order/maintenance_work_order.json"
MR_PY = f"{DT}/maintenance_request/maintenance_request.py"
MR_JSON = f"{DT}/maintenance_request/maintenance_request.json"
SERVICE = "factory_training/maintenance_management/services/maintenance_service.py"


# =========================================================================== machinery
class Solution:
	def __init__(self, exercise: str):
		self.exercise = exercise
		self.files: dict[str, str] = {}

	def current(self, path: str) -> str:
		if path in self.files:
			return self.files[path]
		return (REPO / path).read_text()

	def replace(self, path: str, old: str, new: str) -> None:
		text = self.current(path)
		found = text.count(old)
		if found != 1:
			raise SystemExit(
				f"[{self.exercise}] expected exactly 1 match in {path}, found {found}. "
				f"The baseline changed — update the anchor in build_ex01_ex11.py:\n---\n{old}\n---"
			)
		self.files[path] = text.replace(old, new)

	def new_file(self, path: str, content: str) -> None:
		if (REPO / path).exists():
			raise SystemExit(f"[{self.exercise}] {path} already exists in the baseline")
		self.files[path] = content

	def new_json(self, path: str, data) -> None:
		self.new_file(path, json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")

	def edit_json(self, path: str, change, *, sort_keys: bool = True, bump_modified: bool = True) -> None:
		text = self.current(path)
		data = json.loads(text)
		change(data)
		if bump_modified and isinstance(data, dict) and data.get("modified"):
			# `bench migrate` only re-imports a standard JSON file whose "modified" is newer
			# than the value in the database (gotcha 9).
			data["modified"] = _later(data["modified"])
		out = json.dumps(data, indent=1, sort_keys=sort_keys, ensure_ascii=False)
		self.files[path] = out + ("\n" if text.endswith("\n") else "")

	def write(self) -> None:
		for path in self.files:
			if path.endswith(".py"):
				self.files[path] = _ruff_format(path, self.files[path])
		target = SOLUTIONS / self.exercise / "files"
		if target.exists():
			shutil.rmtree(target)
		patch: list[str] = []
		for path, content in sorted(self.files.items()):
			dest = target / path
			dest.parent.mkdir(parents=True, exist_ok=True)
			dest.write_text(content)

			original_path = REPO / path
			original = original_path.read_text() if original_path.exists() else ""
			if original_path.exists():
				patch.append(f"diff --git a/{path} b/{path}\n")
				from_file = f"a/{path}"
			else:
				patch.append(f"diff --git a/{path} b/{path}\nnew file mode 100644\n")
				from_file = "/dev/null"
			patch.extend(
				_with_eof_markers(
					difflib.unified_diff(
						original.splitlines(keepends=True),
						content.splitlines(keepends=True),
						fromfile=from_file,
						tofile=f"b/{path}",
					)
				)
			)
		(SOLUTIONS / self.exercise / "solution.patch").write_text("".join(patch))
		print(f"{self.exercise}: {len(self.files)} file(s)")


def _ruff_command() -> list[str] | None:
	for command in (["ruff"], ["uv", "tool", "run", "ruff"]):
		try:
			subprocess.run([*command, "--version"], capture_output=True, check=True, cwd=REPO)
			return command
		except OSError, subprocess.CalledProcessError:
			continue
	return None


RUFF = _ruff_command()


def _ruff_format(path: str, source: str) -> str:
	"""Sort imports + format `source` as if it were the file `path` inside the repository."""
	if not RUFF:
		return source
	steps = (
		["check", "--fix", "--select", "I", "--quiet", "--stdin-filename", path, "-"],
		["format", "--quiet", "--stdin-filename", path, "-"],
	)
	for step in steps:
		result = subprocess.run([*RUFF, *step], input=source, capture_output=True, text=True, cwd=REPO)
		if result.stdout:
			source = result.stdout
	return source


def _later(modified: str) -> str:
	value = datetime.datetime.fromisoformat(modified)
	return (value + datetime.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S.%f")


def _with_eof_markers(lines):
	for line in lines:
		if line.endswith("\n"):
			yield line
		else:
			yield line + "\n\\ No newline at end of file\n"


def _field_index(doctype_json: dict, fieldname: str) -> int:
	for index, field in enumerate(doctype_json["fields"]):
		if field["fieldname"] == fieldname:
			return index
	raise SystemExit(f"field {fieldname} not found in {doctype_json['name']}")


def insert_field_after(doctype_json: dict, after: str, *new_fields: dict) -> None:
	order_index = doctype_json["field_order"].index(after) + 1
	field_index = _field_index(doctype_json, after) + 1
	for offset, field in enumerate(new_fields):
		doctype_json["field_order"].insert(order_index + offset, field["fieldname"])
		doctype_json["fields"].insert(field_index + offset, field)


def insert_field_before(doctype_json: dict, before: str, *new_fields: dict) -> None:
	order_index = doctype_json["field_order"].index(before)
	field_index = _field_index(doctype_json, before)
	for offset, field in enumerate(new_fields):
		doctype_json["field_order"].insert(order_index + offset, field["fieldname"])
		doctype_json["fields"].insert(field_index + offset, field)


PERM_FULL = {
	"create": 1,
	"delete": 1,
	"email": 1,
	"export": 1,
	"print": 1,
	"read": 1,
	"report": 1,
	"share": 1,
	"write": 1,
}


def doctype_json(name: str, fields: list[dict], permissions: list[dict], **extra) -> dict:
	data = {
		"actions": [],
		"creation": "2026-12-01 09:00:00",
		"doctype": "DocType",
		"engine": "InnoDB",
		"field_order": [f["fieldname"] for f in fields],
		"fields": fields,
		"links": [],
		"modified": "2026-12-01 09:00:00.000000",
		"modified_by": "Administrator",
		"module": "Maintenance Management",
		"name": name,
		"owner": "Administrator",
		"permissions": permissions,
		"row_format": "Dynamic",
		"sort_field": "creation",
		"sort_order": "DESC",
		"states": [],
	}
	data.update(extra)
	return data


# =========================================================================== EX02
def ex02() -> Solution:
	s = Solution("ex02")
	path = f"{DT}/machine/machine.json"
	s.edit_json(
		path,
		lambda d: insert_field_after(
			d,
			"installation_date",
			{
				"description": "Leave empty if the machine has no warranty. Cannot be before the Installation Date.",
				"fieldname": "warranty_expiry_date",
				"fieldtype": "Date",
				"label": "Warranty Expiry Date",
			},
		),
	)
	py = f"{DT}/machine/machine.py"
	s.replace(
		py,
		'		status: DF.Literal["Active", "Under Maintenance", "Inactive", "Retired"]\n	# end: auto-generated types',
		'		status: DF.Literal["Active", "Under Maintenance", "Inactive", "Retired"]\n'
		"		warranty_expiry_date: DF.Date | None\n	# end: auto-generated types",
	)
	s.replace(
		py,
		"""		if last and next_date and next_date <= last:
			frappe.throw(
				_("Next Maintenance Date must be after the Last Maintenance Date."), title=_("Invalid Date")
			)
""",
		"""		if last and next_date and next_date <= last:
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
""",
	)
	return s


# =========================================================================== EX03
DOWNTIME_PY = '''# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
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
'''

DOWNTIME_JS = """// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.ui.form.on("Machine Downtime Log", {
	setup(frm) {
		// Convenience only: retired machines are hidden in the dropdown.
		frm.set_query("machine", () => ({ filters: { status: ["!=", "Retired"] } }));
	},
});
"""


def ex03() -> Solution:
	s = Solution("ex03")
	folder = f"{DT}/machine_downtime_log"
	fields = [
		{
			"default": "DTL-.YYYY.-",
			"fieldname": "naming_series",
			"fieldtype": "Select",
			"hidden": 1,
			"label": "Series",
			"options": "DTL-.YYYY.-",
			"print_hide": 1,
			"reqd": 1,
			"set_only_once": 1,
		},
		{
			"fieldname": "machine",
			"fieldtype": "Link",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"label": "Machine",
			"options": "Machine",
			"reqd": 1,
		},
		{
			"fetch_from": "machine.machine_name",
			"fieldname": "machine_name",
			"fieldtype": "Data",
			"label": "Machine Name",
			"read_only": 1,
		},
		{
			"default": "Breakdown",
			"fieldname": "reason",
			"fieldtype": "Select",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"label": "Reason",
			"options": "Breakdown\nPlanned Maintenance\nWaiting for Parts\nPower Failure\nOther",
			"reqd": 1,
		},
		{"fieldname": "column_break_times", "fieldtype": "Column Break"},
		{
			"fieldname": "downtime_start",
			"fieldtype": "Datetime",
			"in_list_view": 1,
			"label": "Downtime Start",
			"reqd": 1,
		},
		{
			"description": "Leave empty while the machine is still down.",
			"fieldname": "downtime_end",
			"fieldtype": "Datetime",
			"label": "Downtime End",
		},
		{
			"description": "Calculated by the server from Downtime Start and Downtime End.",
			"fieldname": "duration_hours",
			"fieldtype": "Float",
			"in_list_view": 1,
			"label": "Duration (Hours)",
			"read_only": 1,
		},
		{"fieldname": "remarks_section", "fieldtype": "Section Break"},
		{"fieldname": "remarks", "fieldtype": "Small Text", "label": "Remarks"},
	]
	permissions = [
		{"role": "System Manager", **PERM_FULL},
		{"role": "Maintenance Manager", **PERM_FULL},
		{"create": 1, "print": 1, "read": 1, "report": 1, "role": "Maintenance Technician", "write": 1},
		{"export": 1, "print": 1, "read": 1, "report": 1, "role": "Maintenance Auditor"},
	]
	s.new_file(f"{folder}/__init__.py", "")
	s.new_json(
		f"{folder}/machine_downtime_log.json",
		doctype_json(
			"Machine Downtime Log",
			fields,
			permissions,
			autoname="naming_series:",
			naming_rule='By "Naming Series" field',
			title_field="machine_name",
			track_changes=1,
		),
	)
	s.new_file(f"{folder}/machine_downtime_log.py", DOWNTIME_PY)
	s.new_file(f"{folder}/machine_downtime_log.js", DOWNTIME_JS)
	return s


# =========================================================================== EX04
CATEGORY_PY = """# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from factory_training.maintenance_management.constants import Role
from factory_training.maintenance_management.exceptions import InvalidTechnicianError


class MachineCategory(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		category_name: DF.Data
		default_technician: DF.Link | None
		description: DF.SmallText | None
		maintenance_interval_days: DF.Int
	# end: auto-generated types

	def validate(self):
		# EX04: a Link field only proves that the User exists. Whether the user is a technician
		# is a business rule — the framework cannot know it, so the controller checks it.
		if self.default_technician and not is_active_technician(self.default_technician):
			frappe.throw(
				_("{0} is not an enabled user with the role {1}.").format(
					frappe.bold(self.default_technician), frappe.bold(_(Role.TECHNICIAN))
				),
				exc=InvalidTechnicianError,
				title=_("Invalid Default Technician"),
			)


def is_active_technician(user: str) -> bool:
	return bool(frappe.db.get_value("User", user, "enabled")) and Role.TECHNICIAN in frappe.get_roles(user)
"""


def ex04() -> Solution:
	s = Solution("ex04")
	s.edit_json(
		f"{DT}/machine_category/machine_category.json",
		lambda d: insert_field_after(
			d,
			"maintenance_interval_days",
			{
				"description": "New work orders for machines of this category are assigned to this technician when no technician is chosen.",
				"fieldname": "default_technician",
				"fieldtype": "Link",
				"label": "Default Technician",
				"options": "User",
			},
		),
	)
	s.files[f"{DT}/machine_category/machine_category.py"] = CATEGORY_PY

	s.replace(
		WO_PY,
		"from factory_training.maintenance_management.constants import (\n\tMACHINE,\n\tMAINTENANCE_REQUEST,",
		"from factory_training.maintenance_management.constants import (\n\tMACHINE,\n\tMACHINE_CATEGORY,\n\tMAINTENANCE_REQUEST,",
	)
	s.replace(
		WO_PY,
		"from factory_training.maintenance_management.exceptions import (\n\tDuplicateWorkOrderError,",
		"from factory_training.maintenance_management.doctype.machine_category.machine_category import (\n"
		"\tis_active_technician,\n)\n"
		"from factory_training.maintenance_management.exceptions import (\n\tDuplicateWorkOrderError,",
	)
	s.replace(
		WO_PY,
		"""		if not self.labor_rate:
			self.labor_rate = frappe.db.get_single_value(MAINTENANCE_SETTINGS, "default_labor_rate") or 0
""",
		"""		if not self.labor_rate:
			self.labor_rate = frappe.db.get_single_value(MAINTENANCE_SETTINGS, "default_labor_rate") or 0
		self.set_default_technician()

	def set_default_technician(self):
		\"\"\"EX04: a NEW work order without a technician gets the category's default technician.

		before_insert (not validate) on purpose: the default applies once, when the work order
		is created. Later saves must never overwrite a technician a manager chose or removed.
		\"\"\"
		if self.assigned_technician:
			return  # an explicit choice always wins

		# machine may still be empty here: it is fetched from the request during validate().
		machine = self.machine or (
			self.maintenance_request and frappe.db.get_value(MAINTENANCE_REQUEST, self.maintenance_request, "machine")
		)
		category = machine and frappe.db.get_value(MACHINE, machine, "machine_category")
		default = category and frappe.db.get_value(MACHINE_CATEGORY, category, "default_technician")

		# The default may have been disabled after it was chosen. Skipping it keeps work order
		# creation working; validate_assigned_technician() would otherwise reject the document.
		if default and is_active_technician(default):
			self.assigned_technician = default
""",
	)
	return s


# =========================================================================== EX05
CHECKLIST_PY = """# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class MaintenanceChecklistItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		is_done: DF.Check
		is_mandatory: DF.Check
		item: DF.Data
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		remarks: DF.SmallText | None
	# end: auto-generated types

	# A child row has no lifecycle of its own: the rule "mandatory items must be done" is
	# checked by the parent Maintenance Work Order when it is completed (before_submit).
	pass
"""


def ex05() -> Solution:
	s = Solution("ex05")
	folder = f"{DT}/maintenance_checklist_item"
	fields = [
		{
			"columns": 4,
			"fieldname": "item",
			"fieldtype": "Data",
			"in_list_view": 1,
			"label": "Item",
			"reqd": 1,
		},
		{
			"columns": 1,
			"default": "1",
			"fieldname": "is_mandatory",
			"fieldtype": "Check",
			"in_list_view": 1,
			"label": "Mandatory",
		},
		{
			"columns": 1,
			"default": "0",
			"fieldname": "is_done",
			"fieldtype": "Check",
			"in_list_view": 1,
			"label": "Done",
		},
		{
			"columns": 4,
			"fieldname": "remarks",
			"fieldtype": "Small Text",
			"in_list_view": 1,
			"label": "Remarks",
		},
	]
	s.new_file(f"{folder}/__init__.py", "")
	s.new_json(
		f"{folder}/maintenance_checklist_item.json",
		doctype_json("Maintenance Checklist Item", fields, [], istable=1, editable_grid=1),
	)
	s.new_file(f"{folder}/maintenance_checklist_item.py", CHECKLIST_PY)

	s.edit_json(
		WO_JSON,
		lambda d: insert_field_before(
			d,
			"parts_section",
			{"fieldname": "checklist_section", "fieldtype": "Section Break", "label": "Checklist"},
			{
				"description": "Mandatory items must be ticked before the work order can be completed.",
				"fieldname": "checklist",
				"fieldtype": "Table",
				"label": "Checklist",
				"options": "Maintenance Checklist Item",
			},
		),
	)
	s.replace(
		WO_PY,
		"""		from factory_training.maintenance_management.doctype.maintenance_work_order_part.maintenance_work_order_part import (
			MaintenanceWorkOrderPart,
		)
""",
		"""		from factory_training.maintenance_management.doctype.maintenance_checklist_item.maintenance_checklist_item import (
			MaintenanceChecklistItem,
		)
		from factory_training.maintenance_management.doctype.maintenance_work_order_part.maintenance_work_order_part import (
			MaintenanceWorkOrderPart,
		)
""",
	)
	s.replace(
		WO_PY,
		"		cancellation_reason: DF.SmallText | None\n",
		"		cancellation_reason: DF.SmallText | None\n		checklist: DF.Table[MaintenanceChecklistItem]\n",
	)
	s.replace(
		WO_PY,
		"""		if not self.actual_end_date:
			missing.append(_("Actual End Date"))
""",
		"""		if not self.actual_end_date:
			missing.append(_("Actual End Date"))

		# EX05: every mandatory checklist item must be done. Collected into the same list, so
		# the technician sees ALL missing information in one message.
		open_items = [row.item for row in self.get("checklist") if row.is_mandatory and not row.is_done]
		if open_items:
			missing.append(_("Checklist: {0}").format(", ".join(open_items)))
""",
	)
	return s


# =========================================================================== EX06
def ex06() -> Solution:
	s = Solution("ex06")
	s.edit_json(
		MR_JSON,
		lambda d: insert_field_after(
			d,
			"request_date",
			{
				"description": "Calculated by the server from Request Date and Priority (SLA).",
				"fieldname": "due_date",
				"fieldtype": "Date",
				"in_standard_filter": 1,
				"label": "Due Date",
				"no_copy": 1,
				"read_only": 1,
			},
		),
	)
	s.replace(
		MR_PY,
		"from frappe.utils import getdate, now_datetime, today",
		"from frappe.utils import add_days, getdate, now_datetime, today",
	)
	s.replace(
		MR_PY,
		"MIN_PROBLEM_DESCRIPTION_LENGTH = 10\n",
		"""MIN_PROBLEM_DESCRIPTION_LENGTH = 10

# EX06: Service Level Agreement — how many days the maintenance team has per priority.
SLA_DAYS = {
	"Urgent": 1,
	"High": 3,
	"Medium": 7,
	"Low": 14,
}
""",
	)
	s.replace(
		MR_PY,
		"		amended_from: DF.Link | None\n		machine: DF.Link\n",
		"		amended_from: DF.Link | None\n		due_date: DF.Date | None\n		machine: DF.Link\n",
	)
	s.replace(
		MR_PY,
		"""	def validate(self):
		# Runs on insert, save and submit (not on cancel).
		self.validate_machine()""",
		"""	def validate(self):
		# Runs on insert, save and submit (not on cancel).
		self.set_due_date()
		self.validate_machine()""",
	)
	s.replace(
		MR_PY,
		"""	# ------------------------------------------------------------------ validations
	def set_requested_by(self):""",
		"""	# ------------------------------------------------------------------ validations
	def set_due_date(self):
		\"\"\"EX06: due_date is derived from request_date and priority — always on the server.

		In validate() (not before_save) because validate() also runs on submit, and because
		it overwrites whatever value a client sent. The field is read only in the UI, but
		read_only is only a UI hint: the REST API would accept any value.
		\"\"\"
		days = SLA_DAYS.get(self.priority)
		self.due_date = add_days(getdate(self.request_date), days) if self.request_date and days else None

	def set_requested_by(self):""",
	)
	return s


# =========================================================================== EX07 / EX08
MACHINE_API_EX07 = '''"""Machine API (EX07).

    GET /api/method/factory_training.api.machine.get_machine_history?machine=CNC-001&start=0&page_length=20
    GET /api/v2/method/factory_training.api.machine.get_machine_history?machine=CNC-001
"""

import frappe
from frappe import _

from factory_training.maintenance_management.constants import (
	MACHINE,
	MAINTENANCE_WORK_ORDER,
	MAINTENANCE_WORK_ORDER_PART,
)

MAX_PAGE_LENGTH = 100


@frappe.whitelist(methods=["GET"])
def get_machine_history(machine: str, start: int = 0, page_length: int = 20) -> dict:
	"""Completed and cancelled work orders of one machine, newest first, with their parts."""
	if start < 0:
		frappe.throw(_("start must be 0 or greater."), frappe.ValidationError)
	if not 1 <= page_length <= MAX_PAGE_LENGTH:
		frappe.throw(
			_("page_length must be between 1 and {0}.").format(MAX_PAGE_LENGTH), frappe.ValidationError
		)

	machine_name = frappe.db.get_value(MACHINE, machine, "machine_name")
	if machine_name is None:
		frappe.throw(_("Machine {0} not found.").format(frappe.bold(machine)), frappe.DoesNotExistError)

	# ignore_permissions=False: a technician only gets the work orders assigned to them
	# (permission_query_conditions hook). Ask for ONE extra row to know if there is a next page.
	rows = frappe.qb.get_query(
		MAINTENANCE_WORK_ORDER,
		fields=[
			"name",
			"status",
			"maintenance_type",
			"maintenance_request",
			"technician_name",
			"actual_start_date",
			"actual_end_date",
			"labor_hours",
			"total_cost",
		],
		filters={"machine": machine, "docstatus": ["in", [1, 2]]},
		order_by="actual_end_date desc, name desc",
		limit=page_length + 1,
		offset=start,
		ignore_permissions=False,
	).run(as_dict=True)

	has_more = len(rows) > page_length
	rows = rows[:page_length]
	_attach_parts(rows)

	return {
		"machine": machine,
		"machine_name": machine_name,
		"start": start,
		"page_length": page_length,
		"has_more": has_more,
		"work_orders": rows,
	}


def _attach_parts(work_orders: list[dict]) -> None:
	"""Load the parts of ALL work orders with one query (not one query per work order)."""
	if not work_orders:
		return
	Part = frappe.qb.DocType(MAINTENANCE_WORK_ORDER_PART)
	parts = (
		frappe.qb.from_(Part)
		.select(Part.parent, Part.spare_part, Part.part_name, Part.quantity, Part.amount)
		.where(Part.parenttype == MAINTENANCE_WORK_ORDER)
		.where(Part.parent.isin([wo.name for wo in work_orders]))
		.orderby(Part.idx)
		.run(as_dict=True)
	)
	by_parent: dict[str, list] = {}
	for part in parts:
		by_parent.setdefault(part.pop("parent"), []).append(part)
	for wo in work_orders:
		wo["parts"] = by_parent.get(wo.name, [])
'''


def ex07() -> Solution:
	s = Solution("ex07")
	s.new_file("factory_training/api/machine.py", MACHINE_API_EX07)
	return s


def ex08() -> Solution:
	s = Solution("ex08")
	content = MACHINE_API_EX07.replace(
		'"""Machine API (EX07).',
		'"""Machine API (EX07 + EX08 permission checks).',
	).replace(
		"""	machine_name = frappe.db.get_value(MACHINE, machine, "machine_name")
	if machine_name is None:
		frappe.throw(_("Machine {0} not found.").format(frappe.bold(machine)), frappe.DoesNotExistError)

	# ignore_permissions=False: a technician only gets the work orders assigned to them
	# (permission_query_conditions hook). Ask for ONE extra row to know if there is a next page.
""",
		"""	# EX08 — check permissions explicitly, on the server, before reading anything:
	# 1. the machine itself: Role Permission + User Permissions (e.g. Factory Location).
	#    frappe.get_doc raises DoesNotExistError for an unknown machine.
	machine_doc = frappe.get_doc(MACHINE, machine)
	machine_doc.check_permission("read")
	# 2. the history is maintenance data: the caller must be allowed to read work orders.
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", throw=True)
	machine_name = machine_doc.machine_name

	# 3. row level: ignore_permissions=False applies the permission_query_conditions hook, so a
	#    technician only gets the work orders assigned to them. Ask for ONE extra row to know
	#    whether there is a next page.
""",
	)
	if content == MACHINE_API_EX07:
		raise SystemExit("[ex08] anchor not found in MACHINE_API_EX07")
	s.new_file("factory_training/api/machine.py", content)
	return s


# =========================================================================== EX09
def ex09() -> Solution:
	s = Solution("ex09")
	s.replace(
		SERVICE,
		"\n\n@atomic\ndef start_maintenance(",
		'''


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
	logger.info(f"Work Order {work_order.name} reassigned from {previous} to {technician} by {frappe.session.user}")
	return work_order


@atomic
def start_maintenance(''',
	)
	s.replace(
		"factory_training/api/maintenance_work_order.py",
		"\n\ndef _parse_parts(",
		'''


@frappe.whitelist(methods=["POST"])
def reassign_technician(work_order: str, technician: str, reason: str) -> dict:
	"""EX09: move an Open / In Progress work order to another technician (reason required)."""
	previous = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order, "assigned_technician")
	doc = maintenance_service.reassign_technician(work_order, technician, reason)
	return work_order_response(doc, changed=doc.assigned_technician != previous)


def _parse_parts(''',
	)
	s.replace(
		WO_PY,
		"""		if self.status == WorkOrderStatus.OPEN and (
			self.has_value_changed("status") or self.has_value_changed("assigned_technician")
		):""",
		"""		# Notify the technician when the work is released to them, and when somebody else
		# takes over an Open or In Progress work order (EX09: reassignment).
		released = self.status == WorkOrderStatus.OPEN and self.has_value_changed("status")
		reassigned = self.status in (
			WorkOrderStatus.OPEN,
			WorkOrderStatus.IN_PROGRESS,
		) and self.has_value_changed("assigned_technician")
		if self.assigned_technician and (released or reassigned):""",
	)
	return s


# =========================================================================== EX10
def ex10() -> Solution:
	s = Solution("ex10")
	s.edit_json(
		WO_JSON,
		lambda d: insert_field_after(
			d,
			"labor_hours",
			{
				"default": "0",
				"description": "Hours outside the normal shift, paid at 1.5 x the labor rate.",
				"fieldname": "overtime_hours",
				"fieldtype": "Float",
				"label": "Overtime Hours",
				"no_copy": 1,
				"non_negative": 1,
			},
		),
	)
	cost = "factory_training/maintenance_management/services/maintenance_cost_service.py"
	s.replace(
		cost,
		"    total_labor_cost   = labor_hours * labor_rate\n",
		"    total_labor_cost   = (labor_hours + overtime_hours * OVERTIME_MULTIPLIER) * labor_rate\n",
	)
	s.replace(
		cost,
		"from factory_training.maintenance_management.constants import SPARE_PART\n",
		"""from factory_training.maintenance_management.constants import SPARE_PART

# EX10: overtime is paid at 150 % of the normal labor rate. A named constant instead of a
# "magic number" 1.5 inside the formula: readers see what it means, tests can refer to it.
OVERTIME_MULTIPLIER = 1.5
""",
	)
	s.replace(
		cost,
		'	doc.total_labor_cost = flt(flt(doc.labor_hours) * flt(doc.labor_rate), doc.precision("total_labor_cost"))\n',
		"""	paid_hours = flt(doc.labor_hours) + flt(doc.get("overtime_hours")) * OVERTIME_MULTIPLIER
	doc.total_labor_cost = flt(paid_hours * flt(doc.labor_rate), doc.precision("total_labor_cost"))
""",
	)
	s.replace(
		WO_PY,
		'		maintenance_type: DF.Literal["Corrective", "Preventive", "Inspection"]\n',
		'		maintenance_type: DF.Literal["Corrective", "Preventive", "Inspection"]\n		overtime_hours: DF.Float\n',
	)
	return s


# =========================================================================== EX11
def ex11() -> Solution:
	s = Solution("ex11")
	s.replace(
		"factory_training/maintenance_management/constants.py",
		'	REJECT = "Reject"\n	CANCEL = "Cancel"\n',
		'	REJECT = "Reject"\n	CANCEL = "Cancel"\n	REQUEST_MORE_INFO = "Request More Info"  # EX11\n',
	)

	def add_action(actions: list) -> None:
		if any(a["name"] == "Request More Info" for a in actions):
			raise SystemExit("[ex11] action already in the baseline")
		actions.append(
			{
				"doctype": "Workflow Action Master",
				"name": "Request More Info",
				"workflow_action_name": "Request More Info",
				"modified": "2026-12-01 09:00:00.000000",
			}
		)

	def add_transition(workflows: list) -> None:
		workflow = next(w for w in workflows if w["name"] == "Maintenance Request Workflow")
		workflow["modified"] = _later(workflow["modified"])
		reject = next(i for i, t in enumerate(workflow["transitions"]) if t["action"] == "Reject")
		workflow["transitions"].insert(
			reject + 1,
			{
				"doctype": "Workflow Transition",
				"state": "Open",
				"action": "Request More Info",
				"next_state": "Draft",
				"allowed": "Maintenance Manager",
				"allow_self_approval": 1,
				"send_email_to_creator": 0,
			},
		)

	s.edit_json(
		"factory_training/fixtures/workflow_action_master.json",
		add_action,
		sort_keys=False,
		bump_modified=False,
	)
	s.edit_json(
		"factory_training/fixtures/workflow.json", add_transition, sort_keys=False, bump_modified=False
	)
	s.replace(
		"factory_training/hooks.py",
		'["name", "in", ["Send for Review", "Approve", "Reject", "Cancel", "Release", "Start", "Complete"]]',
		'[\n\t\t\t\t"name",\n\t\t\t\t"in",\n\t\t\t\t[\n\t\t\t\t\t"Send for Review",\n\t\t\t\t\t"Approve",\n\t\t\t\t\t"Reject",\n'
		'\t\t\t\t\t"Cancel",\n\t\t\t\t\t"Request More Info",\n\t\t\t\t\t"Release",\n\t\t\t\t\t"Start",\n'
		'\t\t\t\t\t"Complete",\n\t\t\t\t],\n\t\t\t]',
	)

	s.replace(
		MR_PY,
		"	RequestStatus.OPEN: {RequestStatus.APPROVED, RequestStatus.REJECTED},\n",
		'	# EX11: a manager may send an Open request back to the requester ("Request More Info").\n'
		"	RequestStatus.OPEN: {RequestStatus.APPROVED, RequestStatus.REJECTED, RequestStatus.DRAFT},\n",
	)
	s.replace(
		MR_PY,
		"""		# During submit() Frappe has already set docstatus = 1 before calling validate(),""",
		"""		# EX11: sending a request back is only useful if the requester learns what is missing.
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

		# During submit() Frappe has already set docstatus = 1 before calling validate(),""",
	)

	s.replace(
		SERVICE,
		"\n\n# =========================================================================== Work orders\n",
		'''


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
''',
	)
	s.replace(
		"factory_training/api/maintenance_request.py",
		"    POST /api/method/factory_training.api.maintenance_request.reject_request\n",
		"    POST /api/method/factory_training.api.maintenance_request.reject_request\n"
		"    POST /api/method/factory_training.api.maintenance_request.request_more_info   (EX11)\n",
	)
	s.files["factory_training/api/maintenance_request.py"] = (
		s.current("factory_training/api/maintenance_request.py").rstrip("\n")
		+ '''


@frappe.whitelist(methods=["POST"])
def request_more_info(request: str, review_comment: str) -> dict:
	"""EX11: send an Open request back to the requester (Open -> Draft) with a question."""
	previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
	doc = maintenance_service.request_more_info(request, review_comment=review_comment)
	return request_response(doc, changed=doc.status != previous_status)
'''
	)
	return s


BUILDERS = {
	"ex02": ex02,
	"ex03": ex03,
	"ex04": ex04,
	"ex05": ex05,
	"ex06": ex06,
	"ex07": ex07,
	"ex08": ex08,
	"ex09": ex09,
	"ex10": ex10,
	"ex11": ex11,
}


def main(selected: list[str]) -> None:
	for name in selected or BUILDERS:
		BUILDERS[name]().write()


if __name__ == "__main__":
	main(sys.argv[1:])
