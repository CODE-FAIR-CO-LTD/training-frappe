// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

// Desk form script (runs in the browser, in the /app form view).
// Rule: form scripts improve the user experience; they never enforce business rules.
// Everything below is also checked on the server (maintenance_work_order.py).

frappe.ui.form.on("Maintenance Work Order", {
	setup(frm) {
		// Only show enabled users with the Maintenance Technician role in the dropdown.
		frm.set_query("assigned_technician", () => ({
			query: "factory_training.maintenance_management.queries.link_queries.technician_query",
		}));
		// Only approved requests can be linked.
		frm.set_query("maintenance_request", () => ({
			filters: { status: "Approved", docstatus: 1 },
		}));
		// Only active spare parts can be added to the child table.
		frm.set_query("spare_part", "parts", () => ({ filters: { is_active: 1 } }));
	},

	refresh(frm) {
		if (frm.doc.machine && !frm.is_new()) {
			frm.add_custom_button(__("Machine History"), () => {
				frappe.set_route("query-report", "Machine Maintenance History", {
					machine: frm.doc.machine,
				});
			});
		}
	},

	labor_hours: calculate_preview,
	labor_rate: calculate_preview,
});

frappe.ui.form.on("Maintenance Work Order Part", {
	quantity: calculate_preview,
	parts_remove: calculate_preview,
});

// Instant feedback while typing. The server recalculates everything on save, so a user
// who edits these numbers in the browser cannot change the stored totals.
function calculate_preview(frm) {
	let parts_total = 0;
	(frm.doc.parts || []).forEach((row) => {
		row.amount = flt(row.quantity) * flt(row.unit_cost);
		parts_total += row.amount;
	});
	frm.refresh_field("parts");
	frm.set_value("total_parts_cost", parts_total);
	frm.set_value("total_labor_cost", flt(frm.doc.labor_hours) * flt(frm.doc.labor_rate));
	frm.set_value("total_cost", flt(frm.doc.total_labor_cost) + parts_total);
}
