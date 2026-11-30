"""EX10 — overtime in the labor cost (docs/exercises/practice/ex10-overtime-labor-cost.md).

Contract
    * Maintenance Work Order has ``overtime_hours`` (Float, not negative, default 0) that the
      assigned technician can record.
    * ``maintenance_cost_service.OVERTIME_MULTIPLIER == 1.5``
    * total_labor_cost = (labor_hours + overtime_hours x OVERTIME_MULTIPLIER) x labor_rate
    * total_cost = total_labor_cost + total_parts_cost (unchanged)
"""

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.services import maintenance_cost_service
from factory_training.maintenance_management.services import maintenance_service as service


@exercise("EX10")
class TestEX10OvertimeCost(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		field = frappe.get_meta(MAINTENANCE_WORK_ORDER).get_field("overtime_hours")
		self.assertIsNotNone(
			field, "Not implemented yet: Maintenance Work Order has no field 'overtime_hours'."
		)

	def insert_work_order(self, **values):
		request = self.make_approved_request()
		with self.set_user(self.manager):
			return frappe.get_doc(
				{
					"doctype": MAINTENANCE_WORK_ORDER,
					"maintenance_request": request.name,
					"labor_rate": 300,
					**values,
				}
			).insert()

	def test_field_definition_and_multiplier(self):
		field = frappe.get_meta(MAINTENANCE_WORK_ORDER).get_field("overtime_hours")
		self.assertEqual(field.fieldtype, "Float")
		self.assertTrue(field.non_negative)
		self.assertFalse(field.permlevel)  # the technician must be able to write it
		self.assertEqual(getattr(maintenance_cost_service, "OVERTIME_MULTIPLIER", None), 1.5)

	def test_overtime_is_paid_at_one_and_a_half_times_the_rate(self):
		work_order = self.insert_work_order(
			labor_hours=2, overtime_hours=1, parts=[{"spare_part": self.bearing, "quantity": 1}]
		)
		self.assertEqual(work_order.total_labor_cost, 1050)  # (2 + 1 x 1.5) x 300
		self.assertEqual(work_order.total_parts_cost, 100)
		self.assertEqual(work_order.total_cost, 1150)

	def test_without_overtime_the_formula_is_unchanged(self):
		work_order = self.insert_work_order(labor_hours=2)
		self.assertEqual(work_order.overtime_hours, 0)
		self.assertEqual(work_order.total_labor_cost, 600)

	def test_calculation_works_on_an_unsaved_document(self):
		doc = frappe.get_doc(
			{"doctype": MAINTENANCE_WORK_ORDER, "labor_hours": 1, "overtime_hours": 2, "labor_rate": 200}
		)
		maintenance_cost_service.calculate_maintenance_cost(doc)
		self.assertEqual(doc.total_labor_cost, 800)  # (1 + 2 x 1.5) x 200
		self.assertEqual(doc.total_cost, 800)

	def test_negative_overtime_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.insert_work_order(labor_hours=1, overtime_hours=-1)

	def test_technician_records_overtime_and_completes(self):
		started = self.make_started_work_order()
		with self.set_user(self.technician):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, started.name)
			doc.overtime_hours = 2
			doc.save()
			done = service.complete_maintenance(started.name, findings="f", solution="s", labor_hours=4)

		self.assertEqual(done.status, WorkOrderStatus.COMPLETED)
		rate = done.labor_rate
		self.assertEqual(done.total_labor_cost, (4 + 2 * 1.5) * rate)
