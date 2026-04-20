# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error
from frappe.utils import getdate, nowdate, date_diff
from frappe.utils.xlsxutils import make_xlsx
import json

class NITEmployeePromotion(Document):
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
			"Employee Promotion Cycle",
			{
				"promotion_cycle_year": self.promotion_cycle_year,
				"promotion_cycle_name": self.promotion_cycle_name,
			}
		):
			self.create_employee_promotion_cycle()

		if not frappe.db.exists(
			"Promotion Meeting",
			{
				"promotion_cycle_year": self.promotion_cycle_year,
				"promotion_cycle_name": self.name,
			}
		):
			self.create_promotion_meeting()

	def create_promotion_meeting(self):
		meeting = frappe.new_doc("Promotion Meeting")

		meeting.company = self.company
		meeting.promotion_cycle_name = self.name
		meeting.promotion_cycle_year = self.promotion_cycle_year
		meeting.effective_date = self.effective_date
		meeting.employee_promotion_cycle_name = self.promotion_cycle_name

		for row in self.shortlisted_employees or []:
			new_row = meeting.append("shortlisted_employees", {})
			for key, value in row.as_dict().items():
				if key in [
					"name", "owner", "creation", "modified", "modified_by",
					"parent", "parenttype", "parentfield", "idx", "docstatus"
				]:
					continue
				new_row.set(key, value)

		meeting.insert(ignore_permissions=True)

		frappe.msgprint(
			f"Promotion Meeting <b>{meeting.name}</b> created successfully.",
			alert=True,
			indicator="green"
		)


	def create_employee_promotion_cycle(self):
		cycle = frappe.new_doc("Employee Promotion Cycle")

		cycle.company = self.company
		cycle.employee_promotion_cycle = self.name
		cycle.promotion_cycle_name = self.promotion_cycle_name
		cycle.promotion_cycle_year = self.promotion_cycle_year
		cycle.effective_date = self.effective_date
		cycle.remarks = self.remarks

		for row in self.shortlisted_employees or []:
			new_row = cycle.append("shortlisted_employees", {})
			for key, value in row.as_dict().items():
				if key in [
					"name", "owner", "creation", "modified", "modified_by",
					"parent", "parenttype", "parentfield", "idx", "docstatus"
				]:
					continue
				new_row.set(key, value)

		cycle.insert(ignore_permissions=True)

		frappe.msgprint(
			f"Employee Promotion Cycle <b>{cycle.name}</b> created successfully.",
			alert=True,
			indicator="green"
		)

@frappe.whitelist()
def get_active_employees(department=None, designation=None, grade=None, pay_scale=None):
	filters = {
		"status": "Active"
	}
	# Apply filters only if user selected them
	if department:
		filters["department"] = department
	if designation:
		filters["designation"] = designation
	if grade:
		filters["grade"] = grade
	if pay_scale:
		filters["custom_pay_scale"] = pay_scale

	employees = frappe.get_all(
		"Employee",
		filters=filters,
		fields=[
			"name as employee",
			"employee_name",
			"department",
			"designation",
			"grade",
			"date_of_joining","gender","custom_division","employee_number","date_of_retirement","custom_pay_scale"
		],
		order_by="employee_name asc"
	)
	today = getdate(nowdate())
	for emp in employees:
		doj = emp.get("date_of_joining")

		if doj:
			days = date_diff(today, getdate(doj))
			emp["service_years_int"] = round(days / 365, 2)
			emp["service_year"] = int(days / 365)
		else:
			emp["service_years_int"] = 0
			emp["service_year"] = 0
	return employees

@frappe.whitelist()
def download_active_employee_details_excel(rows_json=None):
	if not rows_json:
		frappe.throw("No data received")

	rows = json.loads(rows_json)

	if not rows:
		frappe.throw("No Active Employee Details to export")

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

	xlsx_file = make_xlsx(data, "Active Employees")

	frappe.response["filename"] = "Active_Employee_Details.xlsx"
	frappe.response["filecontent"] = xlsx_file.getvalue()
	frappe.response["type"] = "binary"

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