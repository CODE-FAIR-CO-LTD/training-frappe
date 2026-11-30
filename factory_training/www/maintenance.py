"""Host page for the optional Vue frontend: https://<site>/maintenance

`npm run build` in frontend/ writes the compiled index.html to factory_training/www/maintenance.html
(git-ignored) and the JS/CSS to factory_training/public/frontend/. Frappe serves
maintenance.html as a Jinja template and calls get_context() first.

hooks.py routes every /maintenance/<anything> URL here, so the Vue router can handle
client-side routes such as /maintenance/work-orders/MWO-2026-00001.
"""

import frappe

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/maintenance"
		raise frappe.Redirect

	# The compiled index.html contains `{% for key in boot %} window[key] = ... {% endfor %}`
	# (frappe-ui's jinjaBootData plugin). frappe-ui sends window.csrf_token with every
	# POST/PUT/DELETE, which Frappe requires for cookie-authenticated requests.
	context.boot = {
		"csrf_token": frappe.sessions.get_csrf_token(),
		"site_name": frappe.local.site,
		"session_user": frappe.session.user,
		"user_roles": frappe.get_roles(),
	}
	# A new CSRF token is stored in the session. This is a GET request, which Frappe rolls
	# back unless asked to commit — so ask for it (the same technique Frappe CRM uses).
	frappe.local.flags.commit = True
	return context
