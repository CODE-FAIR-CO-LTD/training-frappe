"""EX06 — SLA due date on Maintenance Request (docs/exercises/practice/ex06-request-sla-due-date.md).

Contract
    * Maintenance Request has ``due_date`` (Date, read only).
    * The server sets due_date = request_date + SLA days of the priority:
      Urgent 1, High 3, Medium 7, Low 14.
    * A value sent by the client is ignored; the date is recalculated whenever priority or
      request_date change, and it is kept when the request is approved.
"""

import frappe
from frappe.utils import add_days, getdate, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MAINTENANCE_REQUEST
from factory_training.maintenance_management.services import maintenance_service as service

SLA_DAYS = {"Urgent": 1, "High": 3, "Medium": 7, "Low": 14}


@exercise("EX06")
class TestEX06RequestSLA(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		field = frappe.get_meta(MAINTENANCE_REQUEST).get_field("due_date")
		self.assertIsNotNone(field, "Not implemented yet: Maintenance Request has no field 'due_date'.")

	def insert_request(self, **values):
		machine = self.make_machine().name
		with self.set_user(self.operator):
			return frappe.get_doc(
				{
					"doctype": MAINTENANCE_REQUEST,
					"machine": machine,
					"problem_description": "Hydraulic hose is leaking oil.",
					**values,
				}
			).insert()

	def assertDueDate(self, doc, expected):
		value = doc.get("due_date")
		self.assertIsNotNone(value, "due_date was not set")
		self.assertEqual(getdate(value), getdate(expected))

	def test_field_is_a_read_only_date(self):
		field = frappe.get_meta(MAINTENANCE_REQUEST).get_field("due_date")
		self.assertEqual(field.fieldtype, "Date")
		self.assertTrue(field.read_only)

	def test_due_date_for_every_priority(self):
		request_date = add_days(today(), -2)
		for priority, days in SLA_DAYS.items():
			with self.subTest(priority=priority):
				doc = self.insert_request(priority=priority, request_date=request_date)
				self.assertDueDate(doc, add_days(request_date, days))

	def test_due_date_is_stored_in_the_database(self):
		doc = self.insert_request(priority="High", request_date=today())
		self.assertDueDate(frappe.get_doc(MAINTENANCE_REQUEST, doc.name), add_days(today(), 3))

	def test_value_sent_by_the_client_is_ignored(self):
		doc = self.insert_request(priority="Urgent", request_date=today(), due_date=add_days(today(), 60))
		self.assertDueDate(doc, add_days(today(), 1))

	def test_changing_priority_recalculates(self):
		doc = self.insert_request(priority="Low", request_date=today())
		with self.set_user(self.operator):
			doc.priority = "Urgent"
			doc.save()
		self.assertDueDate(doc, add_days(today(), 1))

	def test_changing_request_date_recalculates(self):
		doc = self.insert_request(priority="Medium", request_date=today())
		with self.set_user(self.operator):
			doc.request_date = add_days(today(), -5)
			doc.save()
		self.assertDueDate(doc, add_days(today(), 2))

	def test_due_date_is_kept_after_approval(self):
		machine = self.make_machine().name
		request = self.make_request(machine, priority="High", request_date=add_days(today(), -1))
		with self.set_user(self.manager):
			approved = service.approve_maintenance_request(request.name)
		self.assertDueDate(approved, add_days(today(), 2))
