// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.query_reports["Maintenance Cost by Machine"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("Completed From"),
			fieldtype: "Date",
			default: frappe.datetime.year_start(),
		},
		{
			fieldname: "to_date",
			label: __("Completed To"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "machine_category",
			label: __("Machine Category"),
			fieldtype: "Link",
			options: "Machine Category",
		},
	],
};
