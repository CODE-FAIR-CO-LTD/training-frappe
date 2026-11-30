# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

import frappe
from frappe.utils import add_days, today

from factory_training.maintenance_management.constants import (
	MAINTENANCE_REQUEST,
	MachineStatus,
	RequestStatus,
)
from factory_training.maintenance_management.exceptions import (
	DuplicateMaintenanceRequestError,
	InvalidStatusTransitionError,
	MachineNotServiceableError,
)
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]


class TestMaintenanceRequest(MaintenanceTestCase):
	def insert_request(self, user=None, **values):
		machine = values.pop("machine", None) or self.make_machine().name  # as Administrator
		with self.set_user(user or self.operator):
			return frappe.get_doc(
				{
					"doctype": MAINTENANCE_REQUEST,
					"machine": machine,
					"problem_description": values.pop("problem_description", "Oil is leaking from the pump."),
					**values,
				}
			).insert()

	def test_request_number_is_generated_from_naming_series(self):
		request = self.insert_request()
		self.assertTrue(request.name.startswith("MR-"))
		self.assertEqual(request.request_number, request.name)

	def test_requested_by_is_always_the_current_user(self):
		# An operator cannot report a problem in somebody else's name.
		request = self.insert_request(requested_by=self.other_operator)
		self.assertEqual(request.requested_by, self.operator)

	def test_manager_may_request_on_behalf_of_an_operator(self):
		request = self.insert_request(user=self.manager, requested_by=self.operator)
		self.assertEqual(request.requested_by, self.operator)

	def test_new_request_always_starts_as_draft(self):
		request = self.insert_request(status=RequestStatus.APPROVED)
		self.assertEqual(request.status, RequestStatus.DRAFT)
		self.assertEqual(request.docstatus, 0)

	def test_machine_is_mandatory(self):
		with self.set_user(self.operator), self.assertRaises(frappe.MandatoryError):
			frappe.get_doc(
				{"doctype": MAINTENANCE_REQUEST, "problem_description": "Something is broken here."}
			).insert()

	def test_problem_description_must_be_meaningful(self):
		with self.assertRaises(frappe.ValidationError):
			self.insert_request(problem_description="   broken ")

	def test_request_date_cannot_be_in_the_future(self):
		with self.assertRaises(frappe.ValidationError):
			self.insert_request(request_date=add_days(today(), 1))

	def test_retired_machine_cannot_receive_requests(self):
		machine = self.make_machine(status=MachineStatus.RETIRED)
		with self.assertRaises(MachineNotServiceableError):
			self.insert_request(machine=machine.name)

	def test_duplicate_open_request_for_the_same_machine_is_rejected(self):
		machine = self.make_machine().name
		self.make_request(machine)  # sent for review -> Open
		with self.assertRaises(DuplicateMaintenanceRequestError):
			self.insert_request(user=self.other_operator, machine=machine)

	def test_same_user_cannot_create_two_drafts_for_one_machine(self):
		machine = self.make_machine().name
		self.insert_request(machine=machine)
		with self.assertRaises(DuplicateMaintenanceRequestError):
			self.insert_request(machine=machine)

	def test_different_users_may_have_drafts_for_the_same_machine(self):
		machine = self.make_machine().name
		self.insert_request(machine=machine)
		other = self.insert_request(user=self.other_operator, machine=machine)
		self.assertEqual(other.status, RequestStatus.DRAFT)

	def test_new_request_is_allowed_after_the_previous_one_was_decided(self):
		machine = self.make_machine().name
		self.make_approved_request(machine)
		request = self.insert_request(machine=machine)
		self.assertEqual(request.status, RequestStatus.DRAFT)

	def test_status_cannot_be_set_to_approved_without_submitting(self):
		request = self.make_request()
		with self.set_user(self.manager):
			request = frappe.get_doc(MAINTENANCE_REQUEST, request.name)
			request.status = RequestStatus.APPROVED
			with self.assertRaises(InvalidStatusTransitionError):
				request.save()

	def test_open_request_cannot_be_submitted_without_a_decision(self):
		request = self.make_request()
		with self.set_user(self.manager):
			request = frappe.get_doc(MAINTENANCE_REQUEST, request.name)
			with self.assertRaises(InvalidStatusTransitionError):
				request.submit()  # status is still "Open"
