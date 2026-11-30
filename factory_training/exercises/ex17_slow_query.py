"""EX17 starter — optimise a slow query (docs/exercises/practice/ex17-optimize-slow-query.md).

``get_machine_overview()`` is used by a (fictional) "Machine Overview" page. It returns the
correct result, but it is slow: it runs **1 + 4 x N** queries for N machines (the "N+1
query problem"). With 8 machines that is 33 queries; with 800 machines it is 3,201 queries
for one page load.

Your task: rewrite ``get_machine_overview()`` so that it runs a small, fixed number of
queries (at most 3) no matter how many machines there are — and returns exactly the same
data. Keep the function name, the parameters and the shape of the result.

Result: one dict per machine (sorted by machine name = machine code, ascending)::

    {
        "machine": "CNC-001",
        "machine_name": "CNC Lathe 1",
        "open_work_orders": 1,  # docstatus 0 and status Draft / Open / In Progress
        "completed_work_orders": 2,  # docstatus 1
        "total_cost": 3175.0,  # SUM(total_cost) of completed work orders, 0 if none
        "last_completed_on": datetime | None,  # MAX(actual_end_date) of completed work orders
    }

Machines without any work order are included with zeros / None.
Cancelled work orders (docstatus 2) are ignored everywhere.

Check yourself:

    bench --site ft-test.localhost set-config enable_exercise_tests 1
    bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex17_optimize_query
"""

import frappe

from factory_training.maintenance_management.constants import MACHINE, MAINTENANCE_WORK_ORDER, WorkOrderStatus


def get_machine_overview(location: str | None = None) -> list[dict]:
	filters = {"location": location} if location else {}
	machines = frappe.get_all(
		MACHINE, filters=filters, fields=["name", "machine_name"], order_by="name asc"
	)  # 1 query

	overview = []
	for machine in machines:  # ... and then 4 more queries FOR EVERY machine:
		open_work_orders = frappe.db.count(
			MAINTENANCE_WORK_ORDER,
			{"machine": machine.name, "docstatus": 0, "status": ["in", WorkOrderStatus.ACTIVE]},
		)
		completed_work_orders = frappe.db.count(
			MAINTENANCE_WORK_ORDER, {"machine": machine.name, "docstatus": 1}
		)
		total = frappe.get_all(
			MAINTENANCE_WORK_ORDER,
			filters={"machine": machine.name, "docstatus": 1},
			fields=[{"SUM": "total_cost", "as": "total_cost"}],
		)
		last_completed_on = frappe.db.get_value(
			MAINTENANCE_WORK_ORDER,
			{"machine": machine.name, "docstatus": 1},
			"actual_end_date",
			order_by="actual_end_date desc",
		)
		overview.append(
			{
				"machine": machine.name,
				"machine_name": machine.machine_name,
				"open_work_orders": open_work_orders,
				"completed_work_orders": completed_work_orders,
				"total_cost": (total[0].total_cost if total else None) or 0,
				"last_completed_on": last_completed_on,
			}
		)
	return overview
