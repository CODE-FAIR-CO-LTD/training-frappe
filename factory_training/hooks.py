"""App hooks: how the Factory Training app plugs into the Frappe Framework.

Frappe reads this file to learn what the app adds or changes. Nothing here *runs* business
logic directly; each hook points to a function by its dotted path, and Frappe calls it at
the right moment. This is how an app extends the framework WITHOUT modifying Frappe's own
files (which would be overwritten by the next `bench update`).

Lesson 10 (docs/exercises/lesson_10.md) explains every hook used below.
"""

app_name = "factory_training"
app_title = "Factory Training"
app_publisher = "Factory Maintenance Training Lab"
app_description = "Factory Maintenance Training Lab - Frappe developer training app"
app_email = "training@example.com"
app_license = "mit"

# This app depends only on the Frappe Framework (no ERPNext).
required_apps = []

# When a DocType is saved in developer mode, write Python type hints for its fields into the
# controller ("# begin: auto-generated types" block). Gives IDE auto-completion for doc.fields.
export_python_type_annotations = True

# ---------------------------------------------------------------------------- Installation
# Runs once, after the app's DocTypes are created on a site.
after_install = "factory_training.setup.install.after_install"
# Runs after every `bench migrate` (idempotent: safe to run many times).
after_migrate = ["factory_training.setup.install.after_migrate"]

# ---------------------------------------------------------------------------- Fixtures
# Configuration records that the app owns and ships in factory_training/fixtures/*.json.
# `bench --site <site> export-fixtures --app factory_training` writes them;
# `bench migrate` imports them again (and overwrites local edits of these records).
fixtures = [
	{
		"dt": "Workflow State",
		"filters": [
			["name", "in", ["Draft", "Open", "Approved", "Rejected", "Cancelled", "In Progress", "Completed"]]
		],
	},
	{
		"dt": "Workflow Action Master",
		"filters": [
			[
				"name",
				"in",
				[
					"Send for Review",
					"Approve",
					"Reject",
					"Cancel",
					"Request More Info",
					"Release",
					"Start",
					"Complete",
				],
			]
		],
	},
	{
		"dt": "Workflow",
		"filters": [["name", "in", ["Maintenance Request Workflow", "Maintenance Work Order Workflow"]]],
	},
]

# ---------------------------------------------------------------------------- Permissions
# Row-level rules on top of Role Permissions: a technician only sees assigned work orders.
# See maintenance_management/permissions.py for why both hooks are needed.
permission_query_conditions = {
	"Maintenance Work Order": "factory_training.maintenance_management.permissions.work_order_query_conditions",
}
has_permission = {
	"Maintenance Work Order": "factory_training.maintenance_management.permissions.has_work_order_permission",
}

# ---------------------------------------------------------------------------- Document Events
# React to events of DocTypes that belong to OTHER apps (here: the core User DocType).
# For our own DocTypes we use controller methods instead (machine.py, ...).
doc_events = {
	"User": {
		"on_update": "factory_training.maintenance_management.events.user.on_user_update",
	},
}

# ---------------------------------------------------------------------------- Scheduler
# Requires the scheduler to be enabled on the site:
#   bench --site <site> enable-scheduler
# Other keys: "all" (every few minutes), "hourly", "weekly", "monthly",
# "cron": {"0 7 * * 1-5": [...]} (07:00 on weekdays), and *_long variants for long jobs.
scheduler_events = {
	"daily": [
		"factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders",
		"factory_training.maintenance_management.jobs.preventive_plans.run_preventive_plans",
	],
	"weekly": [
		"factory_training.maintenance_management.jobs.overdue_work_orders.send_overdue_work_order_notifications",
	],
}

# ---------------------------------------------------------------------------- Website
# Optional Vue frontend (see frontend/ and docs/FRONTEND_GUIDE.md). All /maintenance/...
# URLs are served by www/maintenance.py so the Vue router can handle them.
website_route_rules = [
	{"from_route": "/maintenance/<path:app_path>", "to_route": "maintenance"},
]

# ---------------------------------------------------------------------------- Testing
# Called once before `bench run-tests` (creates the roles the tests rely on).
before_tests = "factory_training.setup.install.before_tests"
