import frappe
from frappe.utils import flt


@frappe.whitelist()
def get_employee_loans():

	user = frappe.session.user

	employee = frappe.db.get_value(
		"Employee",
		{"user_id": user},
		["name"],
		as_dict=True
	)

	if not employee:
		frappe.throw("Employee not linked to this user")

	emp_id = employee.name

	# =====================================================
	# LOANS
	# =====================================================

	loans = frappe.get_all(
		"Loan",
		filters={
			"applicant_type": "Employee",
			"applicant": emp_id,
			"docstatus": 1
		},
		fields=[
			"name",
			"loan_product",
			"loan_amount",
			"disbursed_amount",
			"status",
			"posting_date"
		],
		order_by="posting_date desc"
	)

	# =====================================================
	# OUTSTANDING FROM LOAN DEMAND
	# =====================================================


	for loan in loans:

		totals = frappe.db.get_value(
			"Loan",
			loan.name,   
			[
				"loan_amount",
				"total_principal_paid",
				"total_interest_payable",
				"total_amount_paid"
			],
			as_dict=True
		)

		loan_amount = flt(totals.loan_amount)
		principal_paid = flt(totals.total_principal_paid)
		total_paid = flt(totals.total_amount_paid)
		interest_payable = flt(totals.total_interest_payable)

		principal_outstanding = max(loan_amount - principal_paid, 0)

		interest_paid = max(total_paid - principal_paid, 0)

		interest_due = max(interest_payable - interest_paid, 0)

		loan["principal_outstanding"] = principal_outstanding
		loan["interest_due"] = interest_due
		loan["total_due"] = principal_outstanding + interest_due

	# =====================================================
	# PAID EMI HISTORY — LOAN DEMAND
	# =====================================================

	demand_history = frappe.db.sql("""
		SELECT
			ld.loan,
			ld.demand_date,
			ld.demand_amount,
			ld.paid_amount,
			ld.waived_amount,
			ld.outstanding_amount,
			ld.demand_type
		FROM `tabLoan Demand` ld
		JOIN `tabLoan` l ON ld.loan = l.name
		WHERE l.applicant = %s
		  AND l.docstatus = 1
		ORDER BY ld.demand_date DESC
	""", emp_id, as_dict=True)

	# =====================================================
	# EMI SCHEDULE QUERY
	# =====================================================

	schedule = frappe.db.sql("""
		SELECT
			rs.payment_date,
			rs.principal_amount,
			rs.interest_amount,
			rs.total_payment,
			rs.balance_loan_amount,
			lrs.loan
		FROM `tabRepayment Schedule` rs
		JOIN `tabLoan Repayment Schedule` lrs
			ON rs.parent = lrs.name
		JOIN `tabLoan` l
			ON lrs.loan = l.name
		WHERE l.applicant = %s
		  AND l.docstatus = 1
		ORDER BY rs.payment_date ASC
	""", emp_id, as_dict=True)

	# =====================================================
	# SUMMARY
	# =====================================================

	summary = {
		"total_loans": len(loans),
		"total_sanctioned": sum(flt(l.loan_amount) for l in loans),
		"total_disbursed": sum(flt(l.disbursed_amount) for l in loans),
		"total_principal_outstanding": sum(flt(l.principal_outstanding) for l in loans),
		"total_interest_due": sum(flt(l.interest_due) for l in loans),
	}

	return {
		"employee": emp_id,
		"loans": loans,
		"demand_history": demand_history,
		"schedule": schedule,
		"summary": summary
	}