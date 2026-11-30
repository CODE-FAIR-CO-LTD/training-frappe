// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.ui.form.on("Maintenance Request", {
	setup(frm) {
		// Hide retired / inactive machines in the dropdown (the server rejects them anyway).
		frm.set_query("machine", () => ({
			filters: { status: ["not in", ["Retired", "Inactive"]] },
		}));
	},

	refresh(frm) {
		// An approved request without a work order: offer the next step to managers.
		if (
			frm.doc.status === "Approved" &&
			frappe.user.has_role("Maintenance Manager") &&
			frappe.model.can_create("Maintenance Work Order")
		) {
			frm.add_custom_button(__("Create Work Order"), () => {
				frappe.call({
					method: "factory_training.api.maintenance_work_order.create_work_order",
					args: { maintenance_request: frm.doc.name },
					freeze: true,
					callback: (r) => frappe.set_route("Form", "Maintenance Work Order", r.message.name),
				});
			});
		}
	},
});
