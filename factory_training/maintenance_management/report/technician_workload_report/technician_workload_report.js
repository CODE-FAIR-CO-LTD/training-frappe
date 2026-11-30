// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.query_reports["Technician Workload Report"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("Created From"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
		},
		{
			fieldname: "to_date",
			label: __("Created To"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
	],
};
