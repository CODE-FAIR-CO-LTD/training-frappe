// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.ui.form.on("Machine", {
	refresh(frm) {
		if (frm.is_new()) return;

		frm.add_custom_button(__("Maintenance History"), () => {
			frappe.set_route("query-report", "Machine Maintenance History", { machine: frm.doc.name });
		});

		if (!["Retired", "Inactive"].includes(frm.doc.status) && frappe.model.can_create("Maintenance Request")) {
			frm.add_custom_button(__("Report a Problem"), () => {
				frappe.new_doc("Maintenance Request", { machine: frm.doc.name });
			});
		}
	},
});
