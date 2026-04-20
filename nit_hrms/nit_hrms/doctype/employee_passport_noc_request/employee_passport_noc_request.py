# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error
from frappe.utils.pdf import get_pdf
from frappe.utils import today
from frappe import _

class EmployeePassportNOCRequest(Document):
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



@frappe.whitelist()
def download_passport_noc_certificate(docname):
    doc = frappe.get_doc("Employee Passport NOC Request", docname)

    if doc.workflow_state != "Approved":
        frappe.throw(_("Certificate can only be generated after approval."))

    html = frappe.render_template(
        "nit_hrms/templates/print_format/passport_noc_certificate.html",
        {
            "doc": doc,
            "today": today()
        }
    )

    pdf = get_pdf(html)

    frappe.local.response.filename = f"Passport_NOC_{doc.name}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"
