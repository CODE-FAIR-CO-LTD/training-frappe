// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.ui.form.on("Preventive Maintenance Plan", {
	setup(frm) {
		frm.set_query("default_technician", () => ({
			query: "factory_training.maintenance_management.queries.link_queries.technician_query",
		}));
		frm.set_query("machine", () => ({ filters: { status: ["not in", ["Retired", "Inactive"]] } }));
	},

	refresh(frm) {
		if (frm.is_new() || !frm.doc.is_active || !frappe.model.can_create("Maintenance Work Order")) return;
		frm.add_custom_button(__("Generate Work Order Now"), () => {
			frappe.call({
				method: "factory_training.api.preventive_plan.generate_work_order",
				args: { plan: frm.doc.name },
				freeze: true,
				callback: (r) => frappe.set_route("Form", "Maintenance Work Order", r.message.name),
			});
		});
	},
});
