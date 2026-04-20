import frappe
from frappe.utils import flt


# ======================================================
# TRANSACTION GROUPS
# ======================================================

ADDITIONS = (
    "Opening Balance",
    "Subscription",
    "Employer Contribution",
    "Advance Recovery",
    "Interest Credit",
    "Correction (+)",
    "Transfer In"
)

DEDUCTIONS = (
    "Refundable Advance",
    "Non-Refundable Withdrawal",
    "Final Settlement",
    "Correction (-)",
    "Transfer Out"
)


# ======================================================
# MAIN API — SECURE
# ======================================================

@frappe.whitelist()
def get_gpf_passbook(employee,
                     from_date=None,
                     to_date=None,
                     page=1,
                     page_size=20,
                     export=0):

    user = frappe.session.user

    if user != "Administrator":

        roles = frappe.get_roles(user)

        # If NOT HR/Admin → must be own record
        if "HR Manager" not in roles and "HR User" not in roles:

            emp_user = frappe.db.get_value(
                "Employee",
                {"user_id": user},
                "name"
            )

            if emp_user != employee:
                frappe.throw(
                    "Not permitted to view other employees' GPF data"
                )


    # --------------------------------------------------
    # PAGINATION
    # --------------------------------------------------

    page = max(1, int(page or 1))
    page_size = max(1, int(page_size or 20))
    start = (page - 1) * page_size

    # --------------------------------------------------
    # CONDITIONS
    # --------------------------------------------------

    conditions = ["employee_id = %s"]
    params = [employee]

    if from_date:
        conditions.append("posting_date >= %s")
        params.append(from_date)

    if to_date:
        conditions.append("posting_date <= %s")
        params.append(to_date)

    where_clause = " AND ".join(conditions)

    # --------------------------------------------------
    # FETCH PAGINATED LEDGER
    # --------------------------------------------------

    ledger = frappe.db.sql(f"""
        SELECT
            posting_date,
            transaction_type,
            amount_currency,
            balance,
            reference_doctype,
            reference_name
        FROM `tabHRMS GPF Ledger`
        WHERE {where_clause}
        ORDER BY posting_date, creation
        LIMIT %s OFFSET %s
    """, params + [page_size, start], as_dict=True)

    # --------------------------------------------------
    # FORMAT RESULTS
    # --------------------------------------------------

    results = []

    for row in ledger:

        amt = flt(row.amount_currency)

        addition = amt if row.transaction_type in ADDITIONS else ""
        deduction = amt if row.transaction_type in DEDUCTIONS else ""

        results.append({
            "posting_date": frappe.utils.formatdate(row.posting_date),
            "transaction_type": row.transaction_type,
            "addition": addition,
            "deduction": deduction,
            "balance": flt(row.balance),
            "reference": format_reference(
                row.reference_doctype,
                row.reference_name
            )
        })

    # --------------------------------------------------
    # TOTALS (FULL DATASET)
    # --------------------------------------------------

    totals = frappe.db.sql(f"""
        SELECT
            SUM(
                CASE
                    WHEN transaction_type IN {ADDITIONS}
                         AND transaction_type != 'Opening Balance'
                    THEN amount_currency ELSE 0
                END
            ) AS total_contribution,

            SUM(
                CASE
                    WHEN transaction_type IN {DEDUCTIONS}
                    THEN amount_currency ELSE 0
                END
            ) AS total_withdrawal,

            SUM(
                CASE
                    WHEN transaction_type = 'Interest Credit'
                    THEN amount_currency ELSE 0
                END
            ) AS total_interest

        FROM `tabHRMS GPF Ledger`
        WHERE {where_clause}
    """, params, as_dict=True)[0]

    # --------------------------------------------------
    # CURRENT BALANCE
    # --------------------------------------------------

    current_balance = frappe.db.get_value(
        "HRMS GPF Ledger",
        {"employee_id": employee},
        "balance",
        order_by="posting_date desc, creation desc"
    ) or 0

    # --------------------------------------------------
    # TOTAL COUNT
    # --------------------------------------------------

    total = frappe.db.sql(f"""
        SELECT COUNT(name)
        FROM `tabHRMS GPF Ledger`
        WHERE {where_clause}
    """, params)[0][0]

    # --------------------------------------------------
    # EXPORT (FULL DATA)
    # --------------------------------------------------

    if int(export or 0) == 1:

        full_ledger = frappe.db.sql(f"""
            SELECT
                posting_date,
                transaction_type,
                amount_currency,
                balance,
                reference_doctype,
                reference_name
            FROM `tabHRMS GPF Ledger`
            WHERE {where_clause}
            ORDER BY posting_date, creation
        """, params, as_dict=True)

        export_data = []

        for row in full_ledger:

            amt = flt(row.amount_currency)

            export_data.append({
                "posting_date": frappe.utils.formatdate(row.posting_date),
                "transaction_type": row.transaction_type,
                "addition": amt if row.transaction_type in ADDITIONS else "",
                "deduction": amt if row.transaction_type in DEDUCTIONS else "",
                "balance": flt(row.balance),
                "reference": format_reference(
                    row.reference_doctype,
                    row.reference_name
                )
            })

        return export_to_excel(export_data)

    # --------------------------------------------------
    # RESPONSE
    # --------------------------------------------------

    return {
        "results": results,
        "current_balance": flt(current_balance),
        "total": total,
        "total_contribution": flt(totals.total_contribution or 0),
        "total_withdrawal": flt(totals.total_withdrawal or 0),
        "total_interest": flt(totals.total_interest or 0)
    }


# ======================================================
# FORMAT REFERENCE
# ======================================================

def format_reference(dt, name):

    if not dt or not name:
        return ""

    return f"{dt}: {name}"


# ======================================================
# EXPORT TO EXCEL
# ======================================================

def export_to_excel(data):

    columns = [
        "Date",
        "Transaction",
        "Addition",
        "Deduction",
        "Balance",
        "Reference"
    ]

    rows = [columns]

    for d in data:
        rows.append([
            d["posting_date"],
            d["transaction_type"],
            d["addition"],
            d["deduction"],
            d["balance"],
            d["reference"]
        ])

    from frappe.utils.xlsxutils import make_xlsx

    xlsx_file = make_xlsx(rows, "GPF Passbook")

    frappe.response["filename"] = "GPF_Passbook.xlsx"
    frappe.response["filecontent"] = xlsx_file.getvalue()
    frappe.response["type"] = "binary"
