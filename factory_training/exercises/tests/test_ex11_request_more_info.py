"""EX11 — "Request More Info" workflow transition (docs/exercises/practice/ex11-request-more-info-workflow.md).

Contract
    * Workflow Action Master "Request More Info" exists (shipped in fixtures).
    * "Maintenance Request Workflow" has the transition Open --Request More Info--> Draft,
      allowed for Maintenance Manager.
    * The controller allows Open -> Draft, but only with a review_comment
      (otherwise frappe.ValidationError).
    * Service ``maintenance_service.request_more_info(request_name, review_comment)`` and API
      ``factory_training.api.maintenance_request.request_more_info(request, review_comment)`` (POST).
      Only managers (submit permission) may use them; only Open requests can be sent back
      (InvalidStatusTransitionError); a Draft request is returned unchanged.
    * The requester can then edit the Draft and send it for review again.
"""

import frappe
from frappe.model.workflow import WorkflowTransitionError, apply_workflow

from factory_training.exercises.tests.base import ExerciseTestCase, exercise
from factory_training.maintenance_management.constants import MAINTENANCE_REQUEST, RequestStatus
from factory_training.maintenance_management.exceptions import InvalidStatusTransitionError
from factory_training.maintenance_management.services import maintenance_service as service

ACTION = "Request More Info"
WORKFLOW = "Maintenance Request Workflow"


@exercise("EX11")
class TestEX11RequestMoreInfo(ExerciseTestCase):
	def setUp(self):
		super().setUp()
		self.assertTrue(
			frappe.db.exists("Workflow Action Master", ACTION),
			f"Not implemented yet: Workflow Action Master '{ACTION}' does not exist (fixture + bench migrate).",
		)

	def send_back(self, request_name, comment="Which station? Please add the error code.", user=None):
		with self.set_user(user or self.manager):
			return service.request_more_info(request_name, comment)

	def test_workflow_has_the_transition(self):
		transitions = {
			(t.state, t.action, t.next_state, t.allowed)
			for t in frappe.get_doc("Workflow", WORKFLOW).transitions
		}
		self.assertIn(("Open", ACTION, "Draft", "Maintenance Manager"), transitions)

	def test_manager_sends_an_open_request_back_to_draft(self):
		request = self.make_request()
		doc = self.send_back(request.name, comment="Please attach a photo of the leak.")
		self.assertEqual((doc.status, doc.docstatus), (RequestStatus.DRAFT, 0))
		self.assertEqual(doc.review_comment, "Please attach a photo of the leak.")
		self.assertFalse(doc.reviewed_by)

	def test_comment_is_required(self):
		request = self.make_request()
		with self.assertRaises(frappe.ValidationError):
			self.send_back(request.name, comment="  ")
		self.assertEqual(frappe.db.get_value(MAINTENANCE_REQUEST, request.name, "status"), RequestStatus.OPEN)

	def test_plain_workflow_action_without_comment_is_rejected_by_the_controller(self):
		request = self.make_request()
		with self.set_user(self.manager):
			try:
				apply_workflow(frappe.get_doc(MAINTENANCE_REQUEST, request.name), ACTION)
			except WorkflowTransitionError:
				self.fail("The workflow transition is missing — the controller rule was never reached.")
			except frappe.ValidationError:
				pass  # expected: review comment required
			else:
				self.fail("Sending a request back without a review comment must fail.")

	def test_requester_can_edit_and_send_again(self):
		request = self.make_request()
		self.send_back(request.name)

		with self.set_user(self.operator):
			doc = frappe.get_doc(MAINTENANCE_REQUEST, request.name)
			doc.problem_description = "Leak at station 3, error code E-17 on the HMI."
			doc.save()
			doc = apply_workflow(frappe.get_doc(MAINTENANCE_REQUEST, request.name), "Send for Review")
		self.assertEqual(doc.status, RequestStatus.OPEN)

	def test_requester_cannot_use_the_action(self):
		request = self.make_request()
		with (
			self.set_user(self.operator),
			self.assertRaises((WorkflowTransitionError, frappe.PermissionError)),
		):
			apply_workflow(frappe.get_doc(MAINTENANCE_REQUEST, request.name), ACTION)
		with self.assertRaises(frappe.PermissionError):
			self.send_back(request.name, user=self.operator)

	def test_only_open_requests_can_be_sent_back(self):
		approved = self.make_approved_request()
		with self.assertRaises(InvalidStatusTransitionError):
			self.send_back(approved.name)

	def test_draft_request_is_returned_unchanged(self):
		draft = self.make_request(send_for_review=False)
		doc = self.send_back(draft.name)
		self.assertEqual(doc.status, RequestStatus.DRAFT)

	def test_api_is_post_only(self):
		api = frappe.get_attr("factory_training.api.maintenance_request.request_more_info")
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[api], ["POST"])
		request = self.make_request()
		with self.set_user(self.manager):
			response = api(request=request.name, review_comment="Add the machine hour meter reading.")
		self.assertEqual(response["status"], RequestStatus.DRAFT)
		self.assertTrue(response["changed"])
