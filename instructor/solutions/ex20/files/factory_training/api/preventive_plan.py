"""Business API for Preventive Maintenance Plans (EX20 reference solution).

POST /api/method/factory_training.api.preventive_plan.generate_work_order
"""

import frappe

from factory_training.api._responses import work_order_response
from factory_training.maintenance_management.services import preventive_maintenance_service


@frappe.whitelist(methods=["POST"])
def generate_work_order(plan: str) -> dict:
	"""Create the plan's next work order now (or return the one that is still open)."""
	doc, created = preventive_maintenance_service.generate_work_order(plan)
	return work_order_response(doc, changed=created)
