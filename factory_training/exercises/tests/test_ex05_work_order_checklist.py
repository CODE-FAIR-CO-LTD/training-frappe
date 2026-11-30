"""EX05 — checklist child table on Maintenance Work Order
(docs/exercises/practice/ex05-work-order-checklist-child-table.md).

Contract
    * Child DocType (istable) "Maintenance Checklist Item" with fields: item (Data, mandatory),
      is_mandatory (Check, default 1), is_done (Check, default 0), remarks (Small Text).
    * Maintenance Work Order has a Table field ``checklist`` (options "Maintenance Checklist Item").
    * A work order cannot be completed (submitted) while a mandatory item is not done:
      ``factory_training.maintenance_management.exceptions.IncompleteWorkOrderError``.
    * Optional items (is_mandatory = 0) never block completion.
    * The assigned technician can tick items (is_done) on an In Progress work order.
"""

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus
from factory_training.maintenance_management.exceptions import IncompleteWorkOrderError
from factory_training.maintenance_management.services import maintenance_service as service

CHECKLIST_ITEM = "Maintenance Checklist Item"


@exercise("EX05")
class TestEX05WorkOrderChecklist(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		self.assertTrue(
			frappe.db.exists("DocType", CHECKLIST_ITEM),
			f"Not implemented yet: DocType '{CHECKLIST_ITEM}' does not exist.",
		)

	def started_work_order_with(self, items):
		"""items: list of (text, is_mandatory)."""
		work_order = self.make_work_order()  # Open, assigned to self.technician
		with self.set_user(self.manager):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
			for text, mandatory in items:
				doc.append("checklist", {"item": text, "is_mandatory": mandatory})
			doc.save()
		with self.set_user(self.technician):
			service.start_maintenance(work_order.name)
		return work_order.name

	def complete(self, name):
		with self.set_user(self.technician):
			return service.complete_maintenance(name, findings="Checked.", solution="Done.", labor_hours=1)

	def tick(self, name, *texts):
		with self.set_user(self.technician):
			doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, name)
			for row in doc.checklist:
				if row.item in texts:
					row.is_done = 1
			doc.save()

	def test_child_doctype_definition(self):
		meta = frappe.get_meta(CHECKLIST_ITEM)
		self.assertTrue(meta.istable)
		for fieldname, fieldtype in {
			"item": "Data",
			"is_mandatory": "Check",
			"is_done": "Check",
			"remarks": "Small Text",
		}.items():
			field = meta.get_field(fieldname)
			self.assertIsNotNone(field, f"missing field {fieldname}")
			self.assertEqual(field.fieldtype, fieldtype, fieldname)
		self.assertTrue(meta.get_field("item").reqd)

		table = frappe.get_meta(MAINTENANCE_WORK_ORDER).get_field("checklist")
		self.assertIsNotNone(table, "Maintenance Work Order has no 'checklist' table")
		self.assertEqual(table.fieldtype, "Table")
		self.assertEqual(table.options, CHECKLIST_ITEM)

	def test_new_items_are_mandatory_and_open_by_default(self):
		name = self.started_work_order_with([("Lock out power", 1)])
		row = frappe.get_doc(MAINTENANCE_WORK_ORDER, name).checklist[0]
		self.assertEqual((row.is_mandatory, row.is_done), (1, 0))

	def test_open_mandatory_item_blocks_completion(self):
		name = self.started_work_order_with([("Lock out power", 1), ("Test run 10 minutes", 1)])
		self.tick(name, "Lock out power")

		with self.assertRaises(IncompleteWorkOrderError) as ctx:
			self.complete(name)
		self.assertIn("Test run 10 minutes", str(ctx.exception))
		self.assertEqual(
			frappe.db.get_value(MAINTENANCE_WORK_ORDER, name, "status"), WorkOrderStatus.IN_PROGRESS
		)

	def test_optional_items_do_not_block_completion(self):
		name = self.started_work_order_with([("Lock out power", 1), ("Take photos", 0)])
		self.tick(name, "Lock out power")
		self.assertEqual(self.complete(name).status, WorkOrderStatus.COMPLETED)

	def test_technician_ticks_all_items_and_completes(self):
		name = self.started_work_order_with([("Lock out power", 1), ("Clean filter", 1)])
		self.tick(name, "Lock out power", "Clean filter")
		completed = self.complete(name)
		self.assertEqual(completed.status, WorkOrderStatus.COMPLETED)
		self.assertTrue(all(row.is_done for row in completed.checklist))

	def test_work_order_without_checklist_still_completes(self):
		name = self.started_work_order_with([])
		self.assertEqual(self.complete(name).status, WorkOrderStatus.COMPLETED)
