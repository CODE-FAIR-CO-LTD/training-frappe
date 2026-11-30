// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.query_reports["Spare Part Usage"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("Completed From"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -3),
		},
		{
			fieldname: "to_date",
			label: __("Completed To"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "spare_part",
			label: __("Spare Part"),
			fieldtype: "Link",
			options: "Spare Part",
		},
	],
};
