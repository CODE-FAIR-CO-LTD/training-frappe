// Copyright (c) 2026, Factory Maintenance Training Lab and contributors
// For license information, please see license.txt

frappe.ui.form.on("Machine Downtime Log", {
	setup(frm) {
		// Convenience only: retired machines are hidden in the dropdown.
		frm.set_query("machine", () => ({ filters: { status: ["!=", "Retired"] } }));
	},
});
