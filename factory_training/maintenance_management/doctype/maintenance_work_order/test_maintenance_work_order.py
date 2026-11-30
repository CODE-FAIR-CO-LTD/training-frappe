# Copyright (c) 2026, Factory Maintenance Training Lab and Contributors
# See license.txt

"""Work Order validation and cost calculation tests."""

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, today

from factory_training.maintenance_management.constants import (
	MAINTENANCE_SETTINGS,
	MAINTENANCE_WORK_ORDER,
	MaintenanceType,
	WorkOrderStatus,
)
from factory_training.maintenance_management.exceptions import (
	DuplicateWorkOrderError,
	InvalidStatusTransitionError,
	InvalidTechnicianError,
)
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]


class TestMaintenanceWorkOrder(MaintenanceTestCase):
	def new_work_order(self, request=None, **values):
		request = request or self.make_approved_request()
		with self.set_user(self.manager):
			return frappe.get_doc(
				{
					"doctype": MAINTENANCE_WORK_ORDER,
					"maintenance_request": request.name,
					"labor_rate": 300,
					**values,
				}
			).insert()

	# ------------------------------------------------------------------ naming and defaults
	def test_work_order_number_and_machine_come_from_the_system(self):
		request = self.make_approved_request()
		work_order = self.new_work_order(request)
		self.assertTrue(work_order.name.startswith("MWO-"))
		self.assertEqual(work_order.work_order_number, work_order.name)
		self.assertEqual(work_order.machine, request.machine)  # fetched from the request
		self.assertEqual(work_order.status, WorkOrderStatus.DRAFT)

	def test_default_labor_rate_comes_from_settings(self):
		rate = frappe.db.get_single_value(MAINTENANCE_SETTINGS, "default_labor_rate")
		work_order = self.new_work_order(labor_rate=None)
		self.assertEqual(work_order.labor_rate, rate)

	# ------------------------------------------------------------------ cost calculation
	def test_costs_are_calculated_from_labor_and_parts(self):
		work_order = self.new_work_order(
			labor_hours=2.5,
			parts=[
				{"spare_part": self.bearing, "quantity": 3},  # 3 x 100
				{"spare_part": self.belt, "quantity": 2},  # 2 x 250.5
			],
		)
		self.assertEqual(work_order.parts[0].unit_cost, 100)
		self.assertEqual(work_order.parts[0].amount, 300)
		self.assertEqual(work_order.parts[1].amount, 501)
		self.assertEqual(work_order.total_parts_cost, 801)
		self.assertEqual(work_order.total_labor_cost, 750)  # 2.5 x 300
		self.assertEqual(work_order.total_cost, 1551)

	def test_unit_cost_sent_by_the_client_is_ignored(self):
		work_order = self.new_work_order(parts=[{"spare_part": self.bearing, "quantity": 1, "unit_cost": 0}])
		self.assertEqual(work_order.parts[0].unit_cost, 100)

	def test_recorded_unit_cost_does_not_change_when_the_master_price_changes(self):
		part = self.make_spare_part(standard_cost=40)
		work_order = self.new_work_order(parts=[{"spare_part": part, "quantity": 1}])

		frappe.db.set_value("Spare Part", part, "standard_cost", 999)
		with self.set_user(self.manager):
			work_order.reload()
			work_order.labor_hours = 1
			work_order.save()

		self.assertEqual(work_order.parts[0].unit_cost, 40)

	def test_totals_are_recalculated_when_a_row_is_removed(self):
		work_order = self.new_work_order(
			parts=[{"spare_part": self.bearing, "quantity": 1}, {"spare_part": self.belt, "quantity": 1}]
		)
		with self.set_user(self.manager):
			work_order.parts.pop()
			work_order.save()
		self.assertEqual(work_order.total_parts_cost, 100)

	# ------------------------------------------------------------------ quantities and parts
	def test_zero_quantity_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(parts=[{"spare_part": self.bearing, "quantity": 0}])

	def test_negative_quantity_is_rejected(self):
		# The controller's validate() runs BEFORE Frappe's declarative checks (non_negative,
		# mandatory, select options), so our "greater than zero" rule reports first.
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(parts=[{"spare_part": self.bearing, "quantity": -2}])

	def test_inactive_spare_part_cannot_be_used(self):
		part = self.make_spare_part(is_active=0)
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(parts=[{"spare_part": part, "quantity": 1}])

	# ------------------------------------------------------------------ dates
	def test_planned_end_before_planned_start_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(planned_start_date=today(), planned_end_date=add_days(today(), -1))

	def test_actual_end_before_actual_start_is_rejected(self):
		now = now_datetime()
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(
				actual_start_date=add_to_date(now, hours=-1), actual_end_date=add_to_date(now, hours=-2)
			)

	def test_actual_dates_cannot_be_in_the_future(self):
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(actual_start_date=add_to_date(now_datetime(), hours=2))

	# ------------------------------------------------------------------ links and duplicates
	def test_corrective_work_order_requires_a_request(self):
		machine = self.make_machine().name
		with self.set_user(self.manager), self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": MAINTENANCE_WORK_ORDER,
					"machine": machine,
					"maintenance_type": MaintenanceType.CORRECTIVE,
				}
			).insert()

	def test_preventive_work_order_does_not_need_a_request(self):
		work_order = self.make_preventive_work_order(self.make_machine().name)
		self.assertFalse(work_order.maintenance_request)

	def test_request_must_be_approved(self):
		open_request = self.make_request()
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(open_request)

	def test_machine_must_match_the_request(self):
		other_machine = self.make_machine().name
		with self.assertRaises(frappe.ValidationError):
			self.new_work_order(machine=other_machine)

	def test_second_work_order_for_the_same_request_is_rejected(self):
		request = self.make_approved_request()
		self.new_work_order(request)
		with self.assertRaises(DuplicateWorkOrderError):
			self.new_work_order(request)

	# ------------------------------------------------------------------ technician and status
	def test_assigned_technician_must_have_the_technician_role(self):
		with self.assertRaises(InvalidTechnicianError):
			self.new_work_order(assigned_technician=self.operator)

	def test_disabled_technician_cannot_be_assigned(self):
		frappe.db.set_value("User", self.other_technician, "enabled", 0)
		try:
			with self.assertRaises(InvalidTechnicianError):
				self.new_work_order(assigned_technician=self.other_technician)
		finally:
			frappe.db.set_value("User", self.other_technician, "enabled", 1)

	def test_status_cannot_jump_from_draft_to_in_progress(self):
		work_order = self.new_work_order(assigned_technician=self.technician)
		with self.set_user(self.manager):
			work_order.status = WorkOrderStatus.IN_PROGRESS
			with self.assertRaises(InvalidStatusTransitionError):
				work_order.save()

	def test_new_work_order_always_starts_as_draft(self):
		work_order = self.new_work_order(status=WorkOrderStatus.COMPLETED)
		self.assertEqual(work_order.status, WorkOrderStatus.DRAFT)
