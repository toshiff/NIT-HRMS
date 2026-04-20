import frappe
from nit_hrms.nit_hrms.doctype.hrms_gpf_ledger.hrms_gpf_ledger import (
    ensure_opening_balance_entry
)
from nit_hrms.nit_hrms.utils.gpf_loan_validations import is_gpf_loan


def on_submit(doc, method):

    if not doc.loan_product:
        return

    if not is_gpf_loan(doc.loan_product):
        return

    ensure_opening_balance_entry(doc.applicant)

    advance_type = frappe.db.get_value(
        "Loan Product",
        doc.loan_product,
        "custom_loan_type"
    )

    tx_type = (
        "Refundable Advance"
        if (advance_type or "").strip() == "Refundable"
        else "Non-Refundable Withdrawal"
    )

    frappe.get_doc({
        "doctype": "HRMS GPF Ledger",
        "employee_id": doc.applicant,
        "posting_date": doc.posting_date,
        "transaction_type": tx_type,
        "amount_currency": doc.loan_amount,
        "reference_doctype": "Loan",
        "reference_name": doc.name
    }).insert(ignore_permissions=True)