"""Fictional training data: users, master data and maintenance transactions.

All companies, people and serial numbers below are invented. E-mail addresses use the
reserved ``example.com`` domain, so no real mailbox can ever receive a message.

Commands (run from the bench directory):

    # everything: masters + training users + requests/work orders in every state
    bench --site factory-training.localhost execute factory_training.setup.sample_data.create_sample_data

    # only the six training users
    bench --site factory-training.localhost execute factory_training.setup.sample_data.create_training_users

    # remove the sample records again (asks for confirmation)
    bench --site factory-training.localhost execute factory_training.setup.sample_data.reset_sample_data \
        --kwargs "{'confirm': 'yes'}"

The transactions are created through the same service functions as the API and as the
right user (``frappe.set_user``), so the sample data obeys every business rule.
"""

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, today

from factory_training.maintenance_management.constants import (
	FACTORY_LOCATION,
	MACHINE,
	MACHINE_CATEGORY,
	MAINTENANCE_REQUEST,
	MAINTENANCE_WORK_ORDER,
	MAINTENANCE_WORK_ORDER_PART,
	SPARE_PART,
	MachineStatus,
	MaintenanceType,
	Role,
)
from factory_training.maintenance_management.services import maintenance_service as service

DEFAULT_PASSWORD = "Train#Factory2026"

TRAINING_USERS = [
	# email, first name, last name, role
	("ft.operator1@example.com", "Somchai", "Operator", Role.USER),
	("ft.operator2@example.com", "Suda", "Operator", Role.USER),
	("ft.tech1@example.com", "Anan", "Technician", Role.TECHNICIAN),
	("ft.tech2@example.com", "Malee", "Technician", Role.TECHNICIAN),
	("ft.manager@example.com", "Prasert", "Manager", Role.MANAGER),
	("ft.auditor@example.com", "Wipa", "Auditor", Role.AUDITOR),
]
OPERATOR1, OPERATOR2, TECH1, TECH2, MANAGER, AUDITOR = (u[0] for u in TRAINING_USERS)

CATEGORIES = [
	("CNC Machine", 90),
	("Hydraulic Press", 60),
	("Conveyor", 30),
	("Air Compressor", 180),
	("Industrial Robot", 120),
]
LOCATIONS = [
	("Plant A - Machining", "Building A"),
	("Plant A - Assembly", "Building A"),
	("Plant B - Press Shop", "Building B"),
]
PLANT_B = "Plant B - Press Shop"

# code, name, category, location, manufacturer, model, installed, status, next maintenance (days from today)
MACHINES = [
	(
		"CNC-001",
		"CNC Lathe 1",
		"CNC Machine",
		"Plant A - Machining",
		"Acme Machinery",
		"LX-200",
		"2022-03-15",
		MachineStatus.ACTIVE,
		40,
	),
	(
		"CNC-002",
		"CNC Milling Center 2",
		"CNC Machine",
		"Plant A - Machining",
		"Acme Machinery",
		"MX-450",
		"2023-01-10",
		MachineStatus.ACTIVE,
		-2,
	),
	(
		"PRS-001",
		"Hydraulic Press 100T",
		"Hydraulic Press",
		PLANT_B,
		"Contoso Industrial",
		"HP-100",
		"2021-07-01",
		MachineStatus.ACTIVE,
		20,
	),
	(
		"PRS-002",
		"Hydraulic Press 250T",
		"Hydraulic Press",
		PLANT_B,
		"Contoso Industrial",
		"HP-250",
		"2020-05-20",
		MachineStatus.INACTIVE,
		None,
	),
	(
		"CNV-001",
		"Assembly Conveyor Line 1",
		"Conveyor",
		"Plant A - Assembly",
		"Fabrikam Motion",
		"CV-12",
		"2023-09-05",
		MachineStatus.ACTIVE,
		10,
	),
	(
		"CMP-001",
		"Screw Air Compressor 1",
		"Air Compressor",
		PLANT_B,
		"Northwind Air",
		"SC-37",
		"2022-11-11",
		MachineStatus.ACTIVE,
		60,
	),
	(
		"CMP-002",
		"Screw Air Compressor 2",
		"Air Compressor",
		"Plant A - Assembly",
		"Northwind Air",
		"SC-55",
		"2024-02-02",
		MachineStatus.ACTIVE,
		3,
	),
	(
		"RBT-001",
		"Welding Robot Arm",
		"Industrial Robot",
		"Plant A - Assembly",
		"Fabrikam Motion",
		"WR-6",
		"2019-04-18",
		MachineStatus.RETIRED,
		None,
	),
]

# code, name, unit, standard cost (THB), active
SPARE_PARTS = [
	("BRG-6205", "Deep Groove Ball Bearing 6205", "Pcs", 120, 1),
	("BLT-A42", "V-Belt A42", "Pcs", 180, 1),
	("FLT-OIL-10", "Hydraulic Oil Filter", "Pcs", 450, 1),
	("OIL-HYD-46", "Hydraulic Oil ISO VG 46", "Litre", 95, 1),
	("SEAL-KIT-P100", "Press Cylinder Seal Kit", "Set", 2500, 1),
	("FLT-AIR-01", "Compressor Air Filter", "Pcs", 650, 1),
	("GRS-EP2", "EP2 Grease", "Kg", 220, 1),
	("SNS-PROX-12", "Proximity Sensor M12", "Pcs", 890, 1),
	("RLR-CNV-50", "Conveyor Roller 50mm", "Pcs", 350, 1),
	("FUSE-10A", "Fuse 10A (discontinued)", "Box", 150, 0),
]


# =========================================================================== entry points
def create_sample_data(password: str | None = None):
	_guard()
	create_master_data()
	create_training_users(password=password, _commit=False)
	create_transactions()
	# `bench execute` is a command-line entry point, not an HTTP request: nobody commits for
	# us. This is one of the few places where an explicit commit is correct.
	frappe.db.commit()
	print("Sample data created. Log in as one of the training users, e.g.", MANAGER)


def create_training_users(password: str | None = None, _commit: bool = True):
	_guard()
	password = password or frappe.conf.get("training_user_password") or DEFAULT_PASSWORD
	for email, first_name, last_name, role in TRAINING_USERS:
		if frappe.db.exists("User", email):
			continue
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first_name,
				"last_name": last_name,
				"user_type": "System User",
				"send_welcome_email": 0,
				"new_password": password,
				"roles": [{"role": role}],
			}
		)
		user.insert(ignore_permissions=True)

	# User Permission demo: Suda may only work with machines in Plant B.
	if frappe.db.exists(FACTORY_LOCATION, PLANT_B) and not frappe.db.exists(
		"User Permission", {"user": OPERATOR2, "allow": FACTORY_LOCATION, "for_value": PLANT_B}
	):
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": OPERATOR2,
				"allow": FACTORY_LOCATION,
				"for_value": PLANT_B,
				"apply_to_all_doctypes": 1,
			}
		).insert(ignore_permissions=True)

	if _commit:
		frappe.db.commit()
	print(f"Training users are ready. Password: {password}")


def reset_sample_data(confirm: str | None = None):
	"""Delete the sample records (and only those). Records you created yourself are kept."""
	_guard()
	if confirm != "yes":
		print(
			"This deletes all sample machines, parts, requests, work orders and training users.\n"
			"Run again with: --kwargs \"{'confirm': 'yes'}\""
		)
		return

	machine_codes = [m[0] for m in MACHINES]
	work_orders = frappe.get_all(
		MAINTENANCE_WORK_ORDER, filters={"machine": ["in", machine_codes]}, pluck="name"
	)
	requests = frappe.get_all(MAINTENANCE_REQUEST, filters={"machine": ["in", machine_codes]}, pluck="name")

	# Submitted documents cannot be deleted through the ORM (that is the point of submitting).
	# A training reset is the exception, so rows are removed directly. Never do this with
	# production data: it skips validation, links and audit history.
	if work_orders:
		frappe.db.delete(MAINTENANCE_WORK_ORDER_PART, {"parent": ["in", work_orders]})
		frappe.db.delete(MAINTENANCE_WORK_ORDER, {"name": ["in", work_orders]})
	if requests:
		frappe.db.delete(MAINTENANCE_REQUEST, {"name": ["in", requests]})
	for doctype, names in (
		(MAINTENANCE_WORK_ORDER, work_orders),
		(MAINTENANCE_REQUEST, requests),
		(MACHINE, machine_codes),
	):
		if names:
			for log_doctype, field_dt, field_name in (
				("Version", "ref_doctype", "docname"),
				("Comment", "reference_doctype", "reference_name"),
				("Notification Log", "document_type", "document_name"),
			):
				frappe.db.delete(log_doctype, {field_dt: doctype, field_name: ["in", names]})

	frappe.db.delete(MACHINE, {"name": ["in", machine_codes]})
	frappe.db.delete(SPARE_PART, {"name": ["in", [p[0] for p in SPARE_PARTS]]})

	users = [u[0] for u in TRAINING_USERS]
	frappe.db.delete("User Permission", {"user": ["in", users]})
	frappe.db.delete("Notification Log", {"for_user": ["in", users]})
	for user in users:
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, ignore_permissions=True, force=True)

	for name, _days in CATEGORIES:
		if not frappe.db.exists(MACHINE, {"machine_category": name}):
			frappe.db.delete(MACHINE_CATEGORY, {"name": name})
	for name, _building in LOCATIONS:
		if not frappe.db.exists(MACHINE, {"location": name}):
			frappe.db.delete(FACTORY_LOCATION, {"name": name})

	frappe.db.commit()
	print("Sample data removed.")


# =========================================================================== builders
def create_master_data():
	for name, interval in CATEGORIES:
		_insert_if_missing(
			MACHINE_CATEGORY, name, {"category_name": name, "maintenance_interval_days": interval}
		)
	for name, building in LOCATIONS:
		_insert_if_missing(FACTORY_LOCATION, name, {"location_name": name, "building": building})

	for code, name, category, location, maker, model, installed, status, next_days in MACHINES:
		_insert_if_missing(
			MACHINE,
			code,
			{
				"machine_code": code,
				"machine_name": name,
				"machine_category": category,
				"location": location,
				"manufacturer": maker,
				"model": model,
				"serial_number": f"{maker[:3].upper()}-{model}-{code[-3:]}",
				"installation_date": installed,
				"status": status,
				"next_maintenance_date": add_days(today(), next_days) if next_days is not None else None,
				"description": f"Fictional training machine: {name}.",
			},
		)

	for code, name, unit, cost, active in SPARE_PARTS:
		_insert_if_missing(
			SPARE_PART,
			code,
			{
				"part_code": code,
				"part_name": name,
				"unit_of_measure": unit,
				"standard_cost": cost,
				"is_active": active,
			},
		)


def create_transactions():
	if frappe.db.exists(MAINTENANCE_REQUEST, {"machine": ["in", [m[0] for m in MACHINES]]}):
		print("Sample transactions already exist - skipped.")
		return

	now = now_datetime()

	# 1. CNC-001: a completed corrective repair two weeks ago (history for reports).
	request = _as(
		OPERATOR1,
		service.create_maintenance_request,
		machine="CNC-001",
		priority="High",
		request_date=add_days(today(), -15),
		problem_description="Spindle makes a grinding noise above 1,500 rpm and the surface finish is poor.",
	)
	_as(MANAGER, service.approve_maintenance_request, request.name, review_comment="Bearing check required.")
	wo, _ = _as(
		MANAGER,
		service.create_work_order,
		maintenance_request=request.name,
		assigned_technician=TECH1,
		planned_start_date=add_days(today(), -14),
		planned_end_date=add_days(today(), -13),
		work_description="Inspect spindle bearings and replace if worn.",
	)
	_as(TECH1, service.start_maintenance, wo.name, actual_start_date=add_to_date(now, days=-14, hours=-6))
	_as(
		TECH1,
		service.complete_maintenance,
		wo.name,
		findings="Front spindle bearing worn; grease contaminated with chips.",
		solution="Replaced two bearings, cleaned housing and re-greased.",
		labor_hours=5.5,
		actual_end_date=add_to_date(now, days=-14),
		parts=[{"spare_part": "BRG-6205", "quantity": 2}, {"spare_part": "GRS-EP2", "quantity": 0.5}],
	)

	# 2. PRS-001: completed hydraulic repair last week.
	request = _as(
		OPERATOR1,
		service.create_maintenance_request,
		machine="PRS-001",
		priority="Urgent",
		request_date=add_days(today(), -8),
		problem_description="Hydraulic press loses pressure during the pressing stroke; oil found on the floor.",
	)
	_as(MANAGER, service.approve_maintenance_request, request.name)
	wo, _ = _as(
		MANAGER,
		service.create_work_order,
		maintenance_request=request.name,
		assigned_technician=TECH2,
		planned_start_date=add_days(today(), -7),
		planned_end_date=add_days(today(), -6),
		work_description="Find the hydraulic leak and replace the cylinder seals.",
	)
	_as(TECH2, service.start_maintenance, wo.name, actual_start_date=add_to_date(now, days=-7, hours=-8))
	_as(
		TECH2,
		service.complete_maintenance,
		wo.name,
		findings="Main cylinder seal damaged; oil filter clogged.",
		solution="Replaced seal kit and oil filter, refilled 20 litres of hydraulic oil, tested at 100 T.",
		labor_hours=8,
		actual_end_date=add_to_date(now, days=-7),
		parts=[
			{"spare_part": "SEAL-KIT-P100", "quantity": 1},
			{"spare_part": "FLT-OIL-10", "quantity": 1},
			{"spare_part": "OIL-HYD-46", "quantity": 20},
		],
	)

	# 3. CMP-001: approved, technician is working on it now (In Progress).
	request = _as(
		OPERATOR2,
		service.create_maintenance_request,
		machine="CMP-001",
		priority="Medium",
		request_date=add_days(today(), -1),
		problem_description="Compressor trips on high temperature after about 30 minutes of running.",
	)
	_as(MANAGER, service.approve_maintenance_request, request.name)
	wo, _ = _as(
		MANAGER,
		service.create_work_order,
		maintenance_request=request.name,
		assigned_technician=TECH2,
		planned_start_date=today(),
		planned_end_date=add_days(today(), 1),
		work_description="Check cooler, air filter and temperature sensor.",
	)
	_as(TECH2, service.start_maintenance, wo.name, actual_start_date=add_to_date(now, hours=-2))

	# 4. CNV-001: approved, work order released to the technician (Open).
	request = _as(
		OPERATOR1,
		service.create_maintenance_request,
		machine="CNV-001",
		priority="High",
		problem_description="Conveyor belt slips at station 4 and products stop on the line.",
	)
	_as(MANAGER, service.approve_maintenance_request, request.name)
	_as(
		MANAGER,
		service.create_work_order,
		maintenance_request=request.name,
		assigned_technician=TECH1,
		planned_start_date=add_days(today(), 1),
		planned_end_date=add_days(today(), 1),
		work_description="Adjust belt tension and check rollers at station 4.",
	)

	# 5. CNC-002: approved, work order still being planned (Draft, no technician yet).
	request = _as(
		OPERATOR1,
		service.create_maintenance_request,
		machine="CNC-002",
		priority="Low",
		problem_description="Coolant pump is louder than usual; no production impact yet.",
	)
	_as(MANAGER, service.approve_maintenance_request, request.name)
	_as(
		MANAGER,
		service.create_work_order,
		maintenance_request=request.name,
		work_description="Inspect coolant pump during the next planned stop.",
	)

	# 6. PRS-001 again: rejected (duplicate of the completed repair).
	request = _as(
		OPERATOR2,
		service.create_maintenance_request,
		machine="PRS-001",
		priority="Low",
		problem_description="Some oil marks next to the press, please check again.",
	)
	_as(
		MANAGER,
		service.reject_maintenance_request,
		request.name,
		review_comment="Oil marks are from last week's repair; the leak is fixed. Clean the area.",
	)

	# 7. CNC-001: a new request waiting for review (Open).
	_as(
		OPERATOR1,
		service.create_maintenance_request,
		machine="CNC-001",
		priority="Urgent",
		problem_description="Emergency stop button does not latch; machine was locked out.",
	)

	# 8. A Draft request that has not been sent for review yet.
	_as(
		OPERATOR2,
		service.create_maintenance_request,
		machine="CMP-001",
		priority="Low",
		send_for_review=False,
		problem_description="Drain valve timer display is hard to read.",
	)

	# 9. CMP-002: preventive maintenance without a request, released to a technician.
	wo = _as(MANAGER, _create_preventive_work_order, "CMP-002")
	_as(MANAGER, service.assign_technician, wo.name, TECH1)


# =========================================================================== helpers
def _create_preventive_work_order(machine: str):
	doc = frappe.get_doc(
		{
			"doctype": MAINTENANCE_WORK_ORDER,
			"machine": machine,
			"maintenance_type": MaintenanceType.PREVENTIVE,
			"planned_start_date": add_days(today(), 2),
			"planned_end_date": add_days(today(), 2),
			"work_description": "Scheduled service: replace air filter, check oil level and belt.",
		}
	)
	return doc.insert()


def _as(user: str, fn, *args, **kwargs):
	"""Run ``fn`` as ``user`` so permissions and workflow roles are applied for real."""
	previous_user = frappe.session.user
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user(previous_user)


def _insert_if_missing(doctype: str, name: str, values: dict):
	if frappe.db.exists(doctype, name):
		return
	frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)


def _guard():
	if not (frappe.conf.get("developer_mode") or frappe.conf.get("allow_training_data")):
		frappe.throw(
			"Training data can only be created on a development site "
			"(developer_mode = 1 or allow_training_data = 1 in site_config.json)."
		)
