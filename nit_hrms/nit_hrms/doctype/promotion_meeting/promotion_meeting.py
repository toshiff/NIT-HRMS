# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error
from frappe.utils.xlsxutils import make_xlsx
import json
from frappe.utils.pdf import get_pdf
from frappe.utils import today


class PromotionMeeting(Document):

	def validate(self):
		"""
		Runs on every save (including workflow save).
		Promotion Meeting is NOT submittable so we handle:
		- Email trigger on Saved
		- Mandatory validation on Submitted
		"""
		try:
			if (
				self.workflow_state == "Saved"
				and not self.apply_mail_sent
				and (len(self.members or []) > 0 
				and len(self.shortlisted_employees or []) > 0)
			):	
				self.send_apply_notification()
				self.apply_mail_sent = 1
		except Exception:
			nit_hrms_log_error(
				"PromotionMeeting.validate.email",
				frappe.get_traceback(),
				self.name
			)
			raise

		# ---------------------------------------------------------
		# WORKFLOW SUBMIT VALIDATION (ROLLBACK STATE)
		# ---------------------------------------------------------
		try:
			if self.workflow_state == "Submitted":
				try:
					self.validate_before_final_submit()

				except Exception:
					prev_state = frappe.db.get_value(self.doctype, self.name, "workflow_state") or "Saved"
					self.workflow_state = prev_state
					raise

		except Exception:
			nit_hrms_log_error(
				"PromotionMeeting.validate.submit_validation",
				frappe.get_traceback(),
				self.name
			)
			raise



	def on_update(self):
		"""
		Runs after save.
		Keep only Approved related updates here.
		"""

		try:
			if self.remarks_by_approvers:
				frappe.db.set_value(
					self.doctype,
					self.name,
					"remarks_by_approvers",
					None
				)
		except Exception:
			nit_hrms_log_error("PromotionMeeting.on_update.clear_remarks", frappe.get_traceback(), self.name)

		if self.workflow_state != "Approved":
			return

		try:
			if not frappe.db.exists(
				"Employee Promotion Cycle",
				{
					"promotion_cycle_year": self.promotion_cycle_year,
					"employee_promotion_cycle": self.promotion_cycle_name,
				}
			):
				frappe.throw(
					f"Employee Promotion Cycle not found for Year={self.promotion_cycle_year} "
					f"and Name={self.promotion_cycle_name}"
				)

			self.update_employee_promotion_cycle_from_meeting()

		except Exception:
			nit_hrms_log_error("PromotionMeeting.on_update.update_cycle", frappe.get_traceback(), self.name)

	# -------------------------------------------------------------------------
	# EMAIL NOTIFICATION
	# -------------------------------------------------------------------------
	def send_apply_notification(self):
		recipients = set()

		# members
		for row in self.members or []:
			if row.employee:
				email = frappe.db.get_value("Employee", row.employee, "prefered_email")
				if email:
					recipients.add(email)

		# shortlisted employees
		for row in self.shortlisted_employees or []:
			if row.employee:
				email = frappe.db.get_value("Employee", row.employee, "prefered_email")
				if email:
					recipients.add(email)

		recipients = list(recipients)

		if not recipients:
			return

		frappe.sendmail(
			recipients=recipients,
			subject=f"Reg:Promotion Meeting",
			message=f"""
				<p>Promotion Meeting scheduled.</p>
				<p>Meeting Date: <b>{self.meeting_date}</b></p>
				<p>Meeting Time: <b>{self.meeting_time}</b></p>
			""",
			reference_doctype=self.doctype,
			reference_name=self.name,
		)

	# -------------------------------------------------------------------------
	# SUBMIT VALIDATION (WORKFLOW Submit)
	# -------------------------------------------------------------------------
	def validate_before_final_submit(self):
		errors = []

		for row in self.shortlisted_employees or []:
			missing = []

			if not row.committee_decision:
				missing.append("Committee Decision")
			if not row.proposed_department:
				missing.append("Proposed Department")
			if not row.proposed_division:
				missing.append("Proposed Division")
			if not row.proposed_increment_type:
				missing.append("Proposed Increment Type")
			if not row.proposed_increment:
				missing.append("Proposed Increment")
			if not row.proposed_action:
				missing.append("Proposed Action")
			if not row.proposed_designation:
				missing.append("Proposed Designation")
			if not row.proposed_grade:
				missing.append("Proposed Grade")

			if missing:
				errors.append(f"Row #{row.idx} ({row.employee_name or row.employee or ''}): " + ", ".join(missing))

		if errors:
			frappe.throw("<br>".join(errors))


	# -------------------------------------------------------------------------
	# UPDATE EMPLOYEE PROMOTION CYCLE ON APPROVED
	# -------------------------------------------------------------------------
	def update_employee_promotion_cycle_from_meeting(self):
		cycle_name = frappe.db.get_value(
			"Employee Promotion Cycle",
			{"employee_promotion_cycle": self.promotion_cycle_name},
			"name"
		)

		if not cycle_name:
			frappe.throw(
				f"Employee Promotion Cycle not found for Promotion Cycle: {self.promotion_cycle_name}"
			)

		cycle_doc = frappe.get_doc("Employee Promotion Cycle", cycle_name)
		cycle_doc.employee_promotion_cycle = self.promotion_cycle_name
		cycle_doc.meeting_date = self.meeting_date
		cycle_doc.minutes_of_meeting = self.minutes_of_meeting
		cycle_doc.chart = self.chart

		cycle_doc.set("members", [])
		for row in self.members or []:
			new_row = cycle_doc.append("members", {})
			copy_child_row_all_fields(row, new_row)

		cycle_doc.set("shortlisted_employees", [])
		for row in self.shortlisted_employees or []:
			new_row = cycle_doc.append("shortlisted_employees", {})
			copy_child_row_all_fields(row, new_row)

		cycle_doc.save(ignore_permissions=True)

		frappe.msgprint(
			f"Employee Promotion Cycle <b>{cycle_doc.name}</b> updated successfully.",
			alert=True,
			indicator="green"
		)

def copy_child_row_all_fields(source_row, target_row):
		"""
		Copies all fields from source child row to target child row,
		excluding system fields.
		"""
		ignore_fields = {
			"name", "owner", "creation", "modified", "modified_by",
			"parent", "parenttype", "parentfield", "idx", "docstatus"
		}

		for key, value in source_row.as_dict().items():
			if key in ignore_fields:
				continue
			target_row.set(key, value)
			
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





@frappe.whitelist()
def download_promotion_meeting_report(docname):

    doc = frappe.get_doc("Promotion Meeting", docname)

    html = frappe.render_template(
        "nit_hrms/templates/print_format/promotion_meeting.html",
        {
            "doc": doc,
            "today": today()
        }
    )

    pdf = get_pdf(html)

    frappe.local.response.filename = f"Promotion_Meeting_{doc.name}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"