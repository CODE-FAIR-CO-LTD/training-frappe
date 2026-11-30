# Copyright (c) 2026, Factory Maintenance Training Lab and contributors
# For license information, please see license.txt

# This is a *Query Report*: its SQL is stored in maintenance_request_summary.json, not here.
# Query Reports are quick to write but have important limits:
#   * raw SQL: Role Permissions, User Permissions and permission_query_conditions are NOT
#     applied to the rows -> only give the report to roles that may see every request
#     (see "roles" in the JSON: Manager, Auditor, System Manager);
#   * no Python logic, no charts.
# When you need any of those, write a Script Report (see the other reports in this folder).
