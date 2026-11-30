// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

// Query Report: the SQL lives in maintenance_request_summary.json ("query").
// Every %(name)s placeholder in the SQL must have a filter here, and it must always have a
// value (reqd + default), otherwise the query fails.
frappe.query_reports["Maintenance Request Summary"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
	],
};
