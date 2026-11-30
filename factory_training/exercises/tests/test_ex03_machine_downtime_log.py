"""EX03 — new DocType "Machine Downtime Log" (docs/exercises/practice/ex03-machine-downtime-log-doctype.md).

Contract
    DocType "Machine Downtime Log", module Maintenance Management, naming series "DTL-.YYYY.-".
    Fields: machine (Link Machine, mandatory), reason (Select: Breakdown, Planned Maintenance,
    Waiting for Parts, Power Failure, Other; mandatory), downtime_start (Datetime, mandatory),
    downtime_end (Datetime, optional = still down), duration_hours (Float, read only, set by
    the server), remarks (Small Text).
    Rules: start/end not in the future; end >= start; duration_hours = hours between start and
    end rounded to 2 decimals (0 while downtime_end is empty); a value sent by the client for
    duration_hours is ignored.
    Permissions: Maintenance Technician and Maintenance Manager may create; Maintenance User may not.
"""

import frappe
from frappe.utils import add_to_date, now_datetime

from factory_training.exercises.tests.base import ExerciseTestCase, exercise

DOWNTIME_LOG = "Machine Downtime Log"


@exercise("EX03")
class TestEX03MachineDowntimeLog(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		self.assertTrue(
			frappe.db.exists("DocType", DOWNTIME_LOG),
			f"Not implemented yet: DocType '{DOWNTIME_LOG}' does not exist.",
		)

	def make_log(self, user=None, **values):
		machine = values.pop("machine", None) or self.make_machine().name
		now = now_datetime()
		doc = {
			"doctype": DOWNTIME_LOG,
			"machine": machine,
			"reason": "Breakdown",
			"downtime_start": add_to_date(now, hours=-3),
			**values,
		}
		with self.set_user(user or self.technician):
			return frappe.get_doc(doc).insert()

	def test_doctype_definition(self):
		meta = frappe.get_meta(DOWNTIME_LOG)
		self.assertEqual(meta.module, "Maintenance Management")
		expected = {
			"machine": "Link",
			"reason": "Select",
			"downtime_start": "Datetime",
			"downtime_end": "Datetime",
			"duration_hours": "Float",
			"remarks": "Small Text",
		}
		for fieldname, fieldtype in expected.items():
			field = meta.get_field(fieldname)
			self.assertIsNotNone(field, f"missing field {fieldname}")
			self.assertEqual(field.fieldtype, fieldtype, fieldname)
		self.assertEqual(meta.get_field("machine").options, "Machine")
		self.assertTrue(meta.get_field("duration_hours").read_only)

	def test_name_uses_the_naming_series(self):
		log = self.make_log()
		self.assertTrue(log.name.startswith(f"DTL-{now_datetime().year}-"), log.name)

	def test_duration_is_calculated_by_the_server(self):
		now = now_datetime()
		log = self.make_log(
			downtime_start=add_to_date(now, hours=-3), downtime_end=add_to_date(now, minutes=-90)
		)
		self.assertEqual(log.duration_hours, 1.5)

	def test_duration_sent_by_the_client_is_ignored(self):
		now = now_datetime()
		log = self.make_log(
			downtime_start=add_to_date(now, hours=-4),
			downtime_end=add_to_date(now, hours=-2),
			duration_hours=99,
		)
		self.assertEqual(log.duration_hours, 2)

	def test_ongoing_downtime_has_zero_duration(self):
		log = self.make_log(downtime_end=None)
		self.assertEqual(log.duration_hours, 0)

	def test_duration_is_updated_when_the_downtime_ends(self):
		log = self.make_log()
		with self.set_user(self.technician):
			log.downtime_end = add_to_date(log.downtime_start, hours=2, minutes=15)
			log.save()
		self.assertEqual(log.duration_hours, 2.25)

	def test_end_before_start_is_rejected(self):
		now = now_datetime()
		with self.assertRaises(frappe.ValidationError):
			self.make_log(downtime_start=add_to_date(now, hours=-1), downtime_end=add_to_date(now, hours=-2))

	def test_start_in_the_future_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_log(downtime_start=add_to_date(now_datetime(), hours=1))

	def test_machine_is_mandatory(self):
		with self.set_user(self.technician), self.assertRaises(frappe.MandatoryError):
			frappe.get_doc(
				{"doctype": DOWNTIME_LOG, "reason": "Breakdown", "downtime_start": now_datetime()}
			).insert()

	def test_reason_must_be_a_predefined_value(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_log(reason="Lunch Break")

	def test_manager_can_log_downtime(self):
		log = self.make_log(user=self.manager)
		self.assertTrue(log.name)

	def test_maintenance_user_cannot_log_downtime(self):
		with self.assertRaises(frappe.PermissionError):
			self.make_log(user=self.operator)
