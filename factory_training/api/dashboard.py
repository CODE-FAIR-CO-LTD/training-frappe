"""Dashboard data API.

    GET /api/method/factory_training.api.dashboard.get_summary
    GET /api/v2/method/factory_training.api.dashboard.get_summary   (used by the Vue frontend)

``methods=["GET"]``: read-only, so it may be cached and called freely.
The numbers are permission-aware: each user sees totals for the documents they can read.
"""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_SETTINGS
from factory_training.maintenance_management.queries.maintenance_queries import get_dashboard_summary


@frappe.whitelist(methods=["GET"])
def get_summary(days_ahead: int | None = None) -> dict:
	if days_ahead is None:
		days_ahead = frappe.db.get_single_value(MAINTENANCE_SETTINGS, "reminder_days_before") or 7
	if days_ahead < 0 or days_ahead > 365:
		frappe.throw("days_ahead must be between 0 and 365", frappe.ValidationError)
	return get_dashboard_summary(days_ahead=days_ahead)
