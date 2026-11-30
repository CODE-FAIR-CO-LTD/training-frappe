"""EX04 — Machine Category.default_technician (docs/exercises/practice/ex04-category-default-technician.md).

Contract
    * Machine Category has ``default_technician`` (Link -> User, optional).
    * Saving a category whose default technician is not an enabled Maintenance Technician
      raises ``frappe.ValidationError``.
    * A NEW Maintenance Work Order without ``assigned_technician`` gets the default technician
      of its machine's category (it stays Draft — assigning a default does not release it).
    * An explicitly chosen technician is never overwritten.
    * If the default technician has been disabled in the meantime, the work order is created
      without a technician (no error).
"""

import frappe

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import Role, WorkOrderStatus
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import make_user, unique


@exercise("EX04")
class TestEX04CategoryDefaultTechnician(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		field = frappe.get_meta("Machine Category").get_field("default_technician")
		self.assertIsNotNone(
			field, "Not implemented yet: Machine Category has no field 'default_technician'."
		)

	def make_category(self, default_technician=None):
		return (
			frappe.get_doc(
				{
					"doctype": "Machine Category",
					"category_name": unique("EX04 Category "),
					"maintenance_interval_days": 30,
					"default_technician": default_technician,
				}
			)
			.insert()
			.name
		)

	def create_work_order_for(self, category, **kwargs):
		machine = self.make_machine(machine_category=category).name
		request = self.make_approved_request(machine)
		with self.set_user(self.manager):
			work_order, _created = service.create_work_order(maintenance_request=request.name, **kwargs)
		return work_order

	def test_field_links_to_user(self):
		field = frappe.get_meta("Machine Category").get_field("default_technician")
		self.assertEqual(field.fieldtype, "Link")
		self.assertEqual(field.options, "User")

	def test_default_technician_is_used_for_new_work_orders(self):
		category = self.make_category(default_technician=self.other_technician)
		work_order = self.create_work_order_for(category)
		self.assertEqual(work_order.assigned_technician, self.other_technician)
		self.assertEqual(work_order.status, WorkOrderStatus.DRAFT)

	def test_explicit_technician_is_not_overwritten(self):
		category = self.make_category(default_technician=self.other_technician)
		work_order = self.create_work_order_for(category, assigned_technician=self.technician)
		self.assertEqual(work_order.assigned_technician, self.technician)

	def test_category_without_default_leaves_work_order_unassigned(self):
		category = self.make_category()
		work_order = self.create_work_order_for(category)
		self.assertFalse(work_order.assigned_technician)

	def test_preventive_work_order_also_gets_the_default(self):
		category = self.make_category(default_technician=self.other_technician)
		machine = self.make_machine(machine_category=category).name
		work_order = self.make_preventive_work_order(machine)
		self.assertEqual(work_order.assigned_technician, self.other_technician)

	def test_default_technician_must_be_a_technician(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_category(default_technician=self.operator)

	def test_disabled_default_technician_is_skipped(self):
		technician = make_user(Role.TECHNICIAN, "ex04-tech")
		category = self.make_category(default_technician=technician)
		frappe.db.set_value("User", technician, "enabled", 0)

		work_order = self.create_work_order_for(category)
		self.assertFalse(work_order.assigned_technician)

	def test_existing_work_orders_keep_their_technician(self):
		category = self.make_category(default_technician=self.other_technician)
		work_order = self.create_work_order_for(category)

		doc = frappe.get_doc("Machine Category", category)
		doc.default_technician = self.technician
		doc.save()

		self.assertEqual(
			frappe.db.get_value("Maintenance Work Order", work_order.name, "assigned_technician"),
			self.other_technician,
		)
