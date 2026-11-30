"""Names that are used in more than one place in the Maintenance Management module.

Why a constants module?
    Role names, DocType names and status values are *data contracts*: the DocType JSON,
    the Workflow fixtures, the permission hooks, the services and the tests must all
    spell them exactly the same way. Keeping them in one module means a typo becomes an
    ``ImportError`` / ``AttributeError`` instead of a silent bug.

Keep this module boring: plain values only, no logic.
"""

# --------------------------------------------------------------------------- DocTypes
MACHINE = "Machine"
MACHINE_CATEGORY = "Machine Category"
FACTORY_LOCATION = "Factory Location"
SPARE_PART = "Spare Part"
MAINTENANCE_REQUEST = "Maintenance Request"
MAINTENANCE_WORK_ORDER = "Maintenance Work Order"
MAINTENANCE_WORK_ORDER_PART = "Maintenance Work Order Part"
MAINTENANCE_SETTINGS = "Maintenance Settings"


# --------------------------------------------------------------------------- Roles
class Role:
	SYSTEM_MANAGER = "System Manager"
	USER = "Maintenance User"
	TECHNICIAN = "Maintenance Technician"
	MANAGER = "Maintenance Manager"
	AUDITOR = "Maintenance Auditor"

	ALL_MAINTENANCE_ROLES = (USER, TECHNICIAN, MANAGER, AUDITOR)


# --------------------------------------------------------------------------- Machine
class MachineStatus:
	ACTIVE = "Active"
	UNDER_MAINTENANCE = "Under Maintenance"
	INACTIVE = "Inactive"
	RETIRED = "Retired"

	# A request cannot be raised for these machines.
	NOT_SERVICEABLE = (INACTIVE, RETIRED)


# --------------------------------------------------------------------------- Maintenance Request
class RequestStatus:
	DRAFT = "Draft"
	OPEN = "Open"
	APPROVED = "Approved"
	REJECTED = "Rejected"
	CANCELLED = "Cancelled"

	# Requests in these states still "occupy" the machine for duplicate detection.
	ACTIVE = (DRAFT, OPEN)


# Workflow action names (see fixtures/workflow.json). Services call apply_workflow()
# with these names, so they must match the Workflow Action Master records exactly.
class RequestAction:
	SEND_FOR_REVIEW = "Send for Review"
	APPROVE = "Approve"
	REJECT = "Reject"
	CANCEL = "Cancel"
	REQUEST_MORE_INFO = "Request More Info"  # EX11


# --------------------------------------------------------------------------- Work Order
class WorkOrderStatus:
	DRAFT = "Draft"
	OPEN = "Open"
	IN_PROGRESS = "In Progress"
	COMPLETED = "Completed"
	CANCELLED = "Cancelled"

	# Work that is planned or running (not finished, not cancelled).
	ACTIVE = (DRAFT, OPEN, IN_PROGRESS)


class WorkOrderAction:
	RELEASE = "Release"
	START = "Start"
	COMPLETE = "Complete"
	CANCEL = "Cancel"


class MaintenanceType:
	CORRECTIVE = "Corrective"
	PREVENTIVE = "Preventive"
	INSPECTION = "Inspection"
