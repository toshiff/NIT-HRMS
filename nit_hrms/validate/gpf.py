import frappe
from frappe.utils import formatdate
from frappe.utils.pdf import get_pdf


@frappe.whitelist()
def generate_gpf_statement(employee,
                           from_date=None,
                           to_date=None):

    if not employee:
        frappe.throw("Employee is required")

    # --------------------------------------------------
    # DEFAULT DATE RANGE (FULL HISTORY)
    # --------------------------------------------------

    if not from_date:
        from_date = "1900-01-01"

    if not to_date:
        to_date = "2999-12-31"

    emp = frappe.get_doc("Employee", employee)

    # --------------------------------------------------
    # FETCH LEDGER
    # --------------------------------------------------

    ledger = frappe.db.sql("""
        SELECT posting_date, transaction_type,
               amount_currency, balance
        FROM `tabHRMS GPF Ledger`
        WHERE employee_id = %s
        AND docstatus = 1
        AND posting_date BETWEEN %s AND %s
        ORDER BY posting_date, creation
    """, (employee, from_date, to_date), as_dict=True)

    additions = (
        "Opening Balance",
        "Subscription",
        "Employer Contribution",
        "Advance Recovery",
        "Interest Credit",
        "Correction (+)",
        "Transfer In"
    )

    transactions = []

    for row in ledger:

        amt = row.amount_currency or 0

        transactions.append({
            "posting_date": formatdate(row.posting_date),
            "transaction_type": row.transaction_type,
            "addition": amt if row.transaction_type in additions else "",
            "deduction": amt if row.transaction_type not in additions else "",
            "balance": row.balance
        })

    # --------------------------------------------------
    # OPENING BALANCE CALCULATION (BULLETPROOF)
    # --------------------------------------------------

    opening_balance = 0

    prev = frappe.db.sql("""
        SELECT balance
        FROM `tabHRMS GPF Ledger`
        WHERE employee_id = %s
        AND docstatus = 1
        AND posting_date < %s
        ORDER BY posting_date DESC, creation DESC
        LIMIT 1
    """, (employee, from_date))

    if prev:

        opening_balance = prev[0][0] or 0


    elif ledger:

        first = ledger[0]

        if first.transaction_type == "Opening Balance":

            opening_balance = first.balance or 0

        else:

            amt = first.amount_currency or 0

            additions = (
                "Opening Balance",
                "Subscription",
                "Employer Contribution",
                "Advance Recovery",
                "Interest Credit",
                "Correction (+)",
                "Transfer In"
            )

            if first.transaction_type in additions:
                opening_balance = first.balance - amt
            else:
                opening_balance = first.balance + amt


    else:

        opening_balance = frappe.db.get_value(
            "Employee",
            employee,
            "custom_gpf_opening_balance"
        ) or 0


    # --------------------------------------------------
    # INTEREST IN PERIOD
    # --------------------------------------------------

    interest = sum(
        r.amount_currency
        for r in ledger
        if r.transaction_type == "Interest Credit"
    )

    closing_balance = ledger[-1].balance if ledger else opening_balance

    html = frappe.render_template(
        "nit_hrms/templates/print_format/gpf_passbook.html",
        {
            "employee": emp,
            "from_date": from_date,
            "to_date": to_date,
            "transactions": transactions,
            "opening_balance": opening_balance,
            "interest": interest,
            "closing_balance": closing_balance
        }
    )

    pdf = get_pdf(html)

    frappe.response["filename"] = (
        f"GPF_Statement_{employee}_{from_date}_to_{to_date}.pdf"
    )
    frappe.response["filecontent"] = pdf
    frappe.response["type"] = "binary"
