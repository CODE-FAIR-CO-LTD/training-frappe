"""EX20 — Preventive Maintenance Plan, end to end (docs/exercises/practice/ex20-preventive-maintenance-plan.md).

Run after `bench migrate` (the new DocType must exist):

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex20_preventive_plan
"""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, getdate, today

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MaintenanceType, WorkOrderStatus

PLAN = "Preventive Maintenance Plan"
SERVICE = "factory_training.maintenance_management.services.preventive_maintenance_service"
JOBS = "factory_training.maintenance_management.jobs.preventive_plans"


@exercise("EX20")
class TestEX20PreventivePlan(ExerciseTestCase):
	def service(self):
		return frappe.get_module(SERVICE)

	def make_plan(self, machine=None, **values):
		machine = machine or self.make_machine().name
		with self.set_user(self.manager):
			return frappe.get_doc(
				{
					"doctype": PLAN,
					"machine": machine,
					"task_description": "Replace filters and check belts.",
					"interval_days": 30,
					"lead_days": 7,
					"next_due_date": add_days(today(), 3),
					**values,
				}
			).insert()

	def work_orders_for(self, machine):
		return frappe.get_all(
			"Maintenance Work Order",
			filters={"machine": machine, "docstatus": ["<", 2]},
			fields=[
				"name",
				"status",
				"maintenance_type",
				"assigned_technician",
				"planned_start_date",
				"work_description",
			],
		)

	# ------------------------------------------------------------------ DocType
	def test_doctype_fields(self):
		meta = frappe.get_meta(PLAN)
		expected = {
			"machine": "Link",
			"task_description": "Text",
			"interval_days": "Int",
			"lead_days": "Int",
			"next_due_date": "Date",
			"default_technician": "Link",
			"is_active": "Check",
			"last_work_order": "Link",
		}
		for fieldname, fieldtype in expected.items():
			field = meta.get_field(fieldname)
			self.assertIsNotNone(field, f"missing field {fieldname}")
			self.assertEqual(field.fieldtype, fieldtype, fieldname)
		self.assertTrue(meta.get_field("last_work_order").read_only)

	def test_interval_must_be_at_least_one_day(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_plan(interval_days=0)

	def test_retired_machine_is_rejected(self):
		from factory_training.maintenance_management.exceptions import MachineNotServiceableError

		machine = self.make_machine(status="Retired").name
		with self.assertRaises(MachineNotServiceableError):
			self.make_plan(machine)

	def test_default_technician_must_be_a_technician(self):
		from factory_training.maintenance_management.exceptions import InvalidTechnicianError

		with self.assertRaises(InvalidTechnicianError):
			self.make_plan(default_technician=self.operator)

	def test_technician_can_read_but_not_create(self):
		plan = self.make_plan()
		with self.set_user(self.technician):
			self.assertTrue(frappe.has_permission(PLAN, "read", plan.name))
			self.assertFalse(frappe.has_permission(PLAN, "create"))

	# ------------------------------------------------------------------ generation
	def test_due_plan_creates_a_preventive_work_order(self):
		plan = self.make_plan(default_technician=self.technician)
		due_date = getdate(plan.next_due_date)

		result = self.service().create_due_work_orders()

		self.assertEqual(result["failed"], [])
		rows = self.work_orders_for(plan.machine)
		self.assertEqual(len(rows), 1)
		work_order = rows[0]
		self.assertIn(work_order.name, result["created"])
		self.assertEqual(work_order.maintenance_type, MaintenanceType.PREVENTIVE)
		self.assertEqual(getdate(work_order.planned_start_date), due_date)
		self.assertEqual(work_order.work_description, "Replace filters and check belts.")
		# A default technician means: assign and release.
		self.assertEqual(work_order.assigned_technician, self.technician)
		self.assertEqual(work_order.status, WorkOrderStatus.OPEN)

		plan.reload()
		self.assertEqual(plan.last_work_order, work_order.name)
		self.assertEqual(getdate(plan.next_due_date), getdate(add_days(due_date, 30)))

	def test_plan_without_technician_creates_a_draft(self):
		plan = self.make_plan()
		self.service().create_due_work_orders()
		rows = self.work_orders_for(plan.machine)
		self.assertEqual([r.status for r in rows], [WorkOrderStatus.DRAFT])

	def test_plan_that_is_not_due_yet_creates_nothing(self):
		plan = self.make_plan(next_due_date=add_days(today(), 30))  # lead 7 days -> not yet
		self.service().create_due_work_orders()
		self.assertEqual(self.work_orders_for(plan.machine), [])

	def test_inactive_plan_creates_nothing(self):
		plan = self.make_plan(is_active=0)
		self.service().create_due_work_orders()
		self.assertEqual(self.work_orders_for(plan.machine), [])

	def test_running_twice_does_not_create_duplicates(self):
		# Even a plan whose next date is still due after the first run (short interval) must
		# not get a second work order while the first one is not finished.
		plan = self.make_plan(interval_days=1, next_due_date=today())
		self.service().create_due_work_orders()
		self.service().create_due_work_orders()
		self.assertEqual(len(self.work_orders_for(plan.machine)), 1)

	def test_one_failing_plan_does_not_stop_the_others(self):
		good = self.make_plan()
		bad = self.make_plan()
		# The machine is retired after the plan was created -> creating the work order fails.
		frappe.db.set_value("Machine", bad.machine, "status", "Retired")

		errors_before = frappe.db.count("Error Log")
		result = self.service().create_due_work_orders()

		self.assertIn(bad.name, result["failed"])
		self.assertEqual(len(self.work_orders_for(good.machine)), 1)
		self.assertEqual(self.work_orders_for(bad.machine), [])
		self.assertEqual(frappe.db.count("Error Log"), errors_before + 1)
		bad.reload()
		self.assertEqual(getdate(bad.next_due_date), getdate(add_days(today(), 3)))  # unchanged

	# ------------------------------------------------------------------ API
	def test_manager_can_generate_a_work_order_now(self):
		from factory_training.api.preventive_plan import generate_work_order

		plan = self.make_plan(next_due_date=add_days(today(), 60))  # not due, manual trigger
		with self.set_user(self.manager):
			first = generate_work_order(plan=plan.name)
			second = generate_work_order(plan=plan.name)

		self.assertTrue(first["changed"])
		self.assertFalse(second["changed"])
		self.assertEqual(first["name"], second["name"])
		self.assertEqual(len(self.work_orders_for(plan.machine)), 1)

	def test_api_is_post_only_and_for_planners(self):
		from factory_training.api.preventive_plan import generate_work_order

		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[generate_work_order], ["POST"])
		plan = self.make_plan()
		with self.set_user(self.technician), self.assertRaises(frappe.PermissionError):
			generate_work_order(plan=plan.name)

	# ------------------------------------------------------------------ scheduler
	def test_daily_scheduler_entry(self):
		entry = f"{JOBS}.run_preventive_plans"
		self.assertIn(entry, frappe.get_hooks("scheduler_events").get("daily", []))

		with patch("frappe.enqueue") as enqueue:
			frappe.get_module(JOBS).run_preventive_plans()
		enqueue.assert_called_once()
		kwargs = enqueue.call_args.kwargs
		self.assertEqual(kwargs["queue"], "long")
		self.assertTrue(kwargs["deduplicate"])
		self.assertIn(today(), kwargs["job_id"])
