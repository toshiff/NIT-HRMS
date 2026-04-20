# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils.xlsxutils import make_xlsx
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error
import json

class EmployeePromotionWorkOrder(Document):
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
def download_shortlisted_employee_details_excel(rows_json=None):
	if not rows_json:
		frappe.throw("No data received")

	rows = json.loads(rows_json)

	if not rows:
		frappe.throw("No Promoted Employee Details to export")

	header = [
		"Employee",
		"Employee Name",
		"Department",
		"Designation",
		"Grade",
		"Effective Date",
		"Date of Joining",
		"Service Years"
	]

	data = [header]

	for r in rows:
		data.append([
			r.get("employee", ""),
			r.get("employee_name", ""),
			r.get("allotted_department", ""),
			r.get("allotted_designation", ""),
			r.get("allotted_grade", ""),
			r.get("effective_date", ""),
			r.get("date_of_joining", ""),
			r.get("service_years", "")
			
		])

	xlsx_file = make_xlsx(data, "Promoted Employees")

	frappe.response["filename"] = "PromotedEmployee_Details.xlsx"
	frappe.response["filecontent"] = xlsx_file.getvalue()
	frappe.response["type"] = "binary"