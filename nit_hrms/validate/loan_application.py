import frappe
from nit_hrms.nit_hrms.utils.gpf_loan_validations import (
    is_gpf_loan,
    get_current_gpf_balance,
    get_max_gpf_advance
)


def validate_gpf_application(doc, method):

    if not is_gpf_loan(doc.loan_product):
        return

    balance = get_current_gpf_balance(doc.applicant)
    max_allowed = get_max_gpf_advance(doc.applicant)

    if doc.loan_amount > max_allowed:

        frappe.throw(
            f"""
⚠ Requested amount exceeds 75% of GPF balance.

Current Balance : ₹ {balance:,.2f}
Eligible Amount : ₹ {max_allowed:,.2f}
Requested Amount: ₹ {doc.loan_amount:,.2f}

Kindly revise the Loan Amount""",
        )
