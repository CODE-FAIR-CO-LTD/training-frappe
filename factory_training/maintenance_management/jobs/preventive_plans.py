"""Daily scheduler entry for preventive maintenance plans (EX20 reference solution)."""

import frappe
from frappe.utils import today


def run_preventive_plans() -> None:
	"""Scheduler entry point (daily): queue the real work in a background worker."""
	frappe.enqueue(
		"factory_training.maintenance_management.jobs.preventive_plans.create_due_work_orders_job",
		queue="long",
		job_id=f"factory_training::preventive_plans::{today()}",
		deduplicate=True,
	)


def create_due_work_orders_job() -> dict:
	from factory_training.maintenance_management.services.preventive_maintenance_service import (
		create_due_work_orders,
	)

	return create_due_work_orders()
