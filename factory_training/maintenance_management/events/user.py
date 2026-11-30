"""doc_events handlers for the core **User** DocType.

Why a hook and not an edit of ``frappe/core/doctype/user/user.py``?
    That file belongs to the Frappe Framework. Editing it would be lost on the next
    ``bench update`` and would affect every app on the bench. ``doc_events`` in our
    hooks.py lets *our* app react to *another* app's documents without touching its code:

        doc_events = {
            "User": {"on_update": "factory_training.maintenance_management.events.user.on_user_update"},
        }

Use doc_events for DocTypes you do NOT own. For your own DocTypes, put the logic in the
controller (machine.py, maintenance_work_order.py, ...) where readers expect it.
"""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER, WorkOrderStatus


def on_user_update(doc, method=None):
	"""When a technician account is disabled, tell the managers which work must be re-assigned."""
	if doc.enabled or not doc.has_value_changed("enabled"):
		return

	open_work_orders = frappe.get_all(
		MAINTENANCE_WORK_ORDER,
		filters={
			"assigned_technician": doc.name,
			"docstatus": 0,
			"status": ["in", [WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS]],
		},
		pluck="name",
	)
	if not open_work_orders:
		return

	frappe.enqueue(
		"factory_training.maintenance_management.jobs.notifications.notify_managers_about_disabled_technician",
		queue="short",
		enqueue_after_commit=True,
		user=doc.name,
		work_orders=open_work_orders,
	)
