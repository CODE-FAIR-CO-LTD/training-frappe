"""Business exceptions for Maintenance Management.

Why custom exception classes?
    ``frappe.throw(msg)`` raises ``frappe.ValidationError`` by default. That is fine for a
    human reading the message, but code (tests, API clients, the Vue frontend) cannot tell
    *which* rule failed without parsing text. A dedicated class gives every important rule
    a stable, machine-readable name:

    * tests can use ``self.assertRaises(DuplicateWorkOrderError)``
    * API clients receive ``exc_type: "DuplicateWorkOrderError"`` in the error response
    * ``http_status_code`` controls the HTTP status the REST API returns

All classes inherit from ``frappe.ValidationError`` so Frappe still treats them as
validation failures (the transaction is rolled back and the message is shown to the user).
"""

import frappe


class InvalidStatusTransitionError(frappe.ValidationError):
	"""The document cannot move from its current status to the requested one."""

	http_status_code = 409  # Conflict: the request conflicts with the current state


class DuplicateMaintenanceRequestError(frappe.ValidationError):
	"""An active request for the same machine already exists."""

	http_status_code = 409


class DuplicateWorkOrderError(frappe.ValidationError):
	"""A non-cancelled work order already exists for the maintenance request."""

	http_status_code = 409


class InvalidTechnicianError(frappe.ValidationError):
	"""The assigned user is not an enabled Maintenance Technician."""


class IncompleteWorkOrderError(frappe.ValidationError):
	"""The work order is missing information that is required to complete it."""


class MachineNotServiceableError(frappe.ValidationError):
	"""The machine is Inactive or Retired, so it cannot receive maintenance requests."""


class OverlappingWorkOrderError(frappe.ValidationError):
	"""Another active work order of the same machine is planned in an overlapping date range."""

	http_status_code = 409
