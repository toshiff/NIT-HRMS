import frappe


def is_gpf_loan(loan_product):

    if not loan_product:
        return False

    category = frappe.db.get_value(
        "Loan Product",
        loan_product,
        "loan_category"
    )

    return category == "GPF"


def get_current_gpf_balance(employee):

    balance = frappe.db.get_value(
        "HRMS GPF Ledger",
        {
            "employee_id": employee,
        },
        "balance",
        order_by="posting_date desc, creation desc"
    )

    return balance or 0


def get_max_gpf_advance(employee):

    balance = get_current_gpf_balance(employee)

    return balance * 0.75
