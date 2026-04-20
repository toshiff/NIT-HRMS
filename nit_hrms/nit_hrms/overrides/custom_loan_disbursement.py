import frappe
from frappe.utils import flt
from lending.loan_management.doctype.loan_disbursement.loan_disbursement import LoanDisbursement


class CustomLoanDisbursement(LoanDisbursement):

	def set_status_and_amounts(self, cancel=0):
		# run ERPNext core logic first
		super().set_status_and_amounts(cancel)

		schedule_name = frappe.db.get_value(
			"Loan Repayment Schedule",
			{"loan_disbursement": self.name, "docstatus": 1},
			"name"
		)

		if not schedule_name:
			return

		schedule = frappe.get_doc("Loan Repayment Schedule", schedule_name)

		total_principal = 0
		total_interest = 0

		for row in schedule.repayment_schedule:
			total_principal += flt(row.principal_amount)
			total_interest += flt(row.interest_amount)

		total_payment = total_principal + total_interest

		frappe.db.set_value(
			"Loan",
			self.against_loan,
			{
				"total_payment": total_payment,
				"total_interest_payable": total_interest
			},
			update_modified=False
		)