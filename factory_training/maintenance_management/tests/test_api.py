"""Custom API tests: responses, input validation, HTTP methods and permission checks.

The whitelisted functions are called directly (as the right user). That tests everything
the HTTP layer adds on top except routing, which is covered by
``test_http_methods_are_restricted`` and by the curl examples in docs/API_DOCUMENTATION.md.
"""

import frappe

from factory_training.api import dashboard
from factory_training.api import maintenance_request as request_api
from factory_training.api import maintenance_work_order as work_order_api
from factory_training.maintenance_management.constants import RequestStatus, WorkOrderStatus
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


class TestMaintenanceRequestAPI(MaintenanceTestCase):
	def test_create_request_returns_a_predictable_response(self):
		machine = self.make_machine().name
		with self.set_user(self.operator):
			response = request_api.create_request(
				machine=machine, problem_description="Coolant pump is leaking.", priority="High"
			)
		self.assertEqual(
			set(response),
			{"name", "status", "docstatus", "machine", "priority", "requested_by", "reviewed_by", "changed"},
		)
		self.assertEqual(response["status"], RequestStatus.OPEN)
		self.assertEqual(response["requested_by"], self.operator)

	def test_create_request_can_keep_a_draft(self):
		machine = self.make_machine().name
		with self.set_user(self.operator):
			response = request_api.create_request(
				machine=machine, problem_description="Light curtain is dirty.", send_for_review=False
			)
		self.assertEqual(response["status"], RequestStatus.DRAFT)

	def test_invalid_priority_is_rejected(self):
		machine = self.make_machine().name
		with self.set_user(self.operator), self.assertRaises(frappe.ValidationError):
			request_api.create_request(
				machine=machine, problem_description="Noise from gearbox.", priority="ASAP"
			)

	def test_approve_reports_whether_something_changed(self):
		request = self.make_request()
		with self.set_user(self.manager):
			first = request_api.approve_request(request=request.name)
			second = request_api.approve_request(request=request.name)
		self.assertTrue(first["changed"])
		self.assertFalse(second["changed"])
		self.assertEqual(second["status"], RequestStatus.APPROVED)

	def test_auditor_cannot_create_requests(self):
		machine = self.make_machine().name
		with self.set_user(self.auditor), self.assertRaises(frappe.PermissionError):
			request_api.create_request(machine=machine, problem_description="Auditors only read data.")

	def test_operator_cannot_approve_even_an_already_approved_request(self):
		# Permission is checked before the idempotency shortcut.
		request = self.make_approved_request()
		with self.set_user(self.operator), self.assertRaises(frappe.PermissionError):
			request_api.approve_request(request=request.name)

	def test_unknown_request_returns_does_not_exist(self):
		with self.set_user(self.manager), self.assertRaises(frappe.DoesNotExistError):
			request_api.approve_request(request="MR-DOES-NOT-EXIST")


class TestWorkOrderAPI(MaintenanceTestCase):
	def test_complete_maintenance_accepts_parts_as_a_json_string(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			response = work_order_api.complete_maintenance(
				work_order=work_order.name,
				findings="Sensor misaligned.",
				solution="Re-aligned and tested.",
				labor_hours=1,
				parts=f'[{{"spare_part": "{self.bearing}", "quantity": 1}}]',
			)
		self.assertEqual(response["status"], WorkOrderStatus.COMPLETED)
		self.assertEqual(response["total_parts_cost"], 100)
		self.assertEqual(response["total_cost"], 100 + 350)  # default labor rate 350 x 1 h

	def test_malformed_parts_are_rejected(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician):
			for bad in (
				'{"spare_part": "X"}',
				'[{"quantity": 1}]',
				'[{"spare_part": "X", "quantity": "two"}]',
			):
				with self.assertRaises(frappe.ValidationError):
					work_order_api.complete_maintenance(
						work_order=work_order.name, findings="a", solution="b", labor_hours=1, parts=bad
					)

	def test_create_work_order_is_idempotent(self):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			first = work_order_api.create_work_order(maintenance_request=request.name)
			second = work_order_api.create_work_order(maintenance_request=request.name)
		self.assertTrue(first["changed"])
		self.assertFalse(second["changed"])
		self.assertEqual(first["name"], second["name"])

	def test_technician_cannot_create_or_assign_work_orders(self):
		request = self.make_approved_request()
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			work_order_api.create_work_order(maintenance_request=request.name)

		work_order = self.make_work_order(request)
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			work_order_api.assign_technician(work_order=work_order.name, technician=self.other_technician)

	def test_other_technician_cannot_start_someone_elses_work_order(self):
		work_order = self.make_work_order()
		with self.set_user(self.other_technician), self.assertRaises(frappe.PermissionError):
			work_order_api.start_maintenance(work_order=work_order.name)

	def test_operator_cannot_touch_work_orders(self):
		work_order = self.make_work_order()
		with self.set_user(self.operator), self.assertRaises(frappe.PermissionError):
			work_order_api.start_maintenance(work_order=work_order.name)


class TestAPISecurity(MaintenanceTestCase):
	def test_http_methods_are_restricted(self):
		post_only = [
			request_api.create_request,
			request_api.approve_request,
			request_api.reject_request,
			work_order_api.create_work_order,
			work_order_api.assign_technician,
			work_order_api.start_maintenance,
			work_order_api.complete_maintenance,
		]
		for fn in post_only:
			self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[fn], ("POST",), fn.__name__)
		self.assertEqual(
			frappe.allowed_http_methods_for_whitelisted_func[dashboard.get_summary], ("GET", "QUERY")
		)

	def test_guest_cannot_call_business_apis(self):
		with self.set_user("Guest"):
			for fn in (
				request_api.create_request,
				work_order_api.complete_maintenance,
				dashboard.get_summary,
			):
				with self.assertRaises(frappe.PermissionError):
					frappe.is_whitelisted(fn)

	def test_wrong_parameter_types_are_rejected(self):
		work_order = self.make_started_work_order()
		with self.set_user(self.technician), self.assertRaises(frappe.FrappeTypeError):
			work_order_api.complete_maintenance(
				work_order=work_order.name, findings="a", solution="b", labor_hours="a lot"
			)


class TestDashboardAPI(MaintenanceTestCase):
	def test_summary_is_permission_aware(self):
		self.make_work_order()  # assigned to self.technician
		self.make_work_order(technician=self.other_technician)

		# The technician only counts their own work order ...
		with self.set_user(self.technician):
			summary = dashboard.get_summary()
		self.assertEqual(summary["work_orders_by_status"].get(WorkOrderStatus.OPEN), 1)

		# ... the manager counts both (and any others on the site).
		with self.set_user(self.manager):
			summary = dashboard.get_summary()
		self.assertGreaterEqual(summary["work_orders_by_status"].get(WorkOrderStatus.OPEN), 2)

	def test_operator_summary_has_no_work_order_section(self):
		with self.set_user(self.operator):
			summary = dashboard.get_summary()
		self.assertIn("requests_by_status", summary)
		self.assertNotIn("work_orders_by_status", summary)

	def test_days_ahead_is_validated(self):
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			dashboard.get_summary(days_ahead=1000)


class TestFrontendSupportAPIs(MaintenanceTestCase):
	def test_session_info_lists_maintenance_roles(self):
		from factory_training.api.session import get_session_info

		with self.set_user(self.technician):
			info = get_session_info()
		self.assertEqual(info["user"], self.technician)
		self.assertEqual(info["roles"], ["Maintenance Technician"])
		self.assertTrue(info["is_technician"])
		self.assertFalse(info["is_manager"])

	def test_get_technicians_is_for_managers_only(self):
		with self.set_user(self.manager):
			names = {t.name for t in work_order_api.get_technicians()}
		self.assertIn(self.technician, names)
		self.assertNotIn(self.operator, names)

		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			work_order_api.get_technicians()
