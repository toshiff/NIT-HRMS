# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error
from frappe.utils.xlsxutils import make_xlsx
import json

class EmployeePromotionCycle(Document):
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

		if self.workflow_state != "Approved":
			return

		if not frappe.db.exists(
			"Employee Promotion Work Order",
			{
				"promotion_cycle_year": self.promotion_cycle_year,
				"employee_promotion_cycle": self.name,
			}
		):
			self.create_employee_promotion_workorder()

	def create_employee_promotion_workorder(self):
		cycle = frappe.new_doc("Employee Promotion Work Order")

		cycle.company = self.company
		cycle.employee_promotion_cycle = self.name
		cycle.promotion_cycle_name = self.promotion_cycle_name
		cycle.promotion_cycle_year = self.promotion_cycle_year

		for row in self.shortlisted_employees or []:
			new_row = cycle.append("promoted_employees", {})
			new_row.employee = row.employee
			new_row.employee_number = row.employee_number
			new_row.employee_name = row.employee_name
			new_row.date_of_joining = row.date_of_joining
			new_row.service_year = row.service_year
			new_row.gender = row.gender
			new_row.date_of_retirement = row.date_of_retirement
			new_row.current_designation = row.current_designation
			new_row.current_division = row.current_division
			new_row.current_grade = row.current_grade
			new_row.current_department = row.current_department
			new_row.current_salary_structure = row.current_salary_structure

			new_row.allotted_division = row.proposed_division
			new_row.allotted_designation = row.proposed_designation
			new_row.action = row.proposed_action
			new_row.increment_type = row.proposed_increment_type
			new_row.allotted_department = row.proposed_department
			new_row.allotted_grade = row.proposed_grade
			new_row.increment_given = row.proposed_increment
			new_row.allotted_salary_structure = row.proposed_salary_structure
			new_row.remarks = row.remarks

		cycle.insert(ignore_permissions=True)

		frappe.msgprint(
			f"Employee Promotion Work Order <b>{cycle.name}</b> created successfully.",
			alert=True,
			indicator="green"
		)
@frappe.whitelist()
def download_shortlisted_employee_details_excel(rows_json=None):
	if not rows_json:
		frappe.throw("No data received")

	rows = json.loads(rows_json)

	if not rows:
		frappe.throw("No Shortlisted Employee Details to export")

	header = [
		"Employee",
		"Employee Name",
		"Department",
		"Designation",
		"Grade",
		"Date of Joining",
		"Service Years",
	]

	data = [header]

	for r in rows:
		data.append([
			r.get("employee", ""),
			r.get("employee_name", ""),
			r.get("department", ""),
			r.get("designation", ""),
			r.get("grade", ""),
			r.get("date_of_joining", ""),
			r.get("service_years", ""),
		])

	xlsx_file = make_xlsx(data, "Shortlisted Employees")

	frappe.response["filename"] = "Shortlisted_Employee_Details.xlsx"
	frappe.response["filecontent"] = xlsx_file.getvalue()
	frappe.response["type"] = "binary"