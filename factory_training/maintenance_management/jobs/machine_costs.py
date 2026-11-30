"""Background job: keep Machine.total_maintenance_cost up to date (EX13 reference solution).

Queued by the Maintenance Work Order controller (on_submit / on_cancel) with
``enqueue_after_commit=True``: the job only runs if the completion/cancellation really
committed, and it then reads committed data.
"""

import frappe
from frappe.query_builder.functions import Coalesce, Sum
from frappe.utils import flt

from factory_training.maintenance_management.constants import MACHINE, MAINTENANCE_WORK_ORDER


def update_machine_total_cost(machine: str) -> None:
	# A job runs later than the request that queued it: the machine may be gone by now.
	if not frappe.db.exists(MACHINE, machine):
		return

	WorkOrder = frappe.qb.DocType(MAINTENANCE_WORK_ORDER)
	total = (
		frappe.qb.from_(WorkOrder)
		.select(Coalesce(Sum(WorkOrder.total_cost), 0))
		.where((WorkOrder.machine == machine) & (WorkOrder.docstatus == 1))
		.run()
	)[0][0]

	# set_value, not doc.save(): this is a derived statistic, not a user edit.
	# * update_modified=False keeps `modified`, so a user who has the Machine form open does
	#   not get "Document has been modified after you have opened it".
	# * no validate()/version/notifications are needed for a recalculated number.
	# Recalculating from scratch (not "+= this work order's cost") makes the job idempotent:
	# running it twice, or out of order, still gives the right total.
	frappe.db.set_value(MACHINE, machine, "total_maintenance_cost", flt(total), update_modified=False)
