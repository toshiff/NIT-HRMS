# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error


class HigherEducationPermissionRequest(Document):
	def on_update(self):
		try:
		# Only clear after workflow action is processed
			if self.remarks_by_approvers:
				frappe.db.set_value(
					self.doctype,
					self.name,
					"remarks_by_approvers",
					None
				)
		except Exception:
			nit_hrms_log_error("on_update", frappe.get_traceback(), self.name)
