import frappe
import datetime



# ======================================================
# FINANCIAL YEAR (APR–MAR)
# ======================================================

def get_financial_year(date=None):

    if not date:
        date = frappe.utils.getdate()

    return date.year if date.month >= 4 else date.year - 1


# ======================================================
# GET INTEREST RATE
# ======================================================

def get_gpf_interest_rate(year):

    fy = f"{year}-{year+1}"

    rate = frappe.db.get_value(
        "GPF Interest",
        {"fiscal_year": fy},
        "rate"
    )

    if not rate:
        frappe.throw(f"GPF interest rate not defined for FY {fy}")

    return float(rate)


# ======================================================
# BALANCE AS ON DATE (NO docstatus filter)
# ======================================================

def get_balance_on_date(employee_id, date):

    bal = frappe.db.sql("""
        SELECT balance
        FROM `tabHRMS GPF Ledger`
        WHERE employee_id = %s
        AND posting_date <= %s
        ORDER BY posting_date DESC, creation DESC
        LIMIT 1
    """, (employee_id, date))

    return float(bal[0][0]) if bal else 0.0


# ======================================================
# CALCULATE INTEREST (APR → MAR)
# ======================================================

def calculate_gpf_interest(employee_id, year):

    rate = get_gpf_interest_rate(year)
    total_interest = 0

    # APR → DEC
    for month in range(4, 13):
        date = datetime.date(year, month, 1)
        balance = get_balance_on_date(employee_id, date)
        total_interest += balance * rate / 100 / 12

    # JAN → MAR
    for month in range(1, 4):
        date = datetime.date(year + 1, month, 1)
        balance = get_balance_on_date(employee_id, date)
        total_interest += balance * rate / 100 / 12

    return round(total_interest)


# ======================================================
# REBUILD RUNNING BALANCES (DRAFT-BASED)
# ======================================================

def rebuild_gpf_balances(employee_id):

    entries = frappe.get_all(
        "HRMS GPF Ledger",
        filters={"employee_id": employee_id},
        fields=[
            "name",
            "posting_date",
            "transaction_type",
            "amount_currency"
        ],
        order_by="posting_date, creation"
    )

    additions = [
        "Opening Balance",
        "Subscription",
        "Employer Contribution",
        "Advance Recovery",
        "Interest Credit",
        "Correction (+)",
        "Transfer In"
    ]

    deductions = [
        "Refundable Advance",
        "Non-Refundable Withdrawal",
        "Final Settlement",
        "Correction (-)",
        "Transfer Out"
    ]

    balance = 0

    for e in entries:

        amt = e.amount_currency or 0

        if e.transaction_type in additions:
            balance += amt

        elif e.transaction_type in deductions:
            balance -= amt

        frappe.db.set_value(
            "HRMS GPF Ledger",
            e.name,
            "balance",
            balance,
            update_modified=False
        )


# ======================================================
# CREDIT INTEREST — SINGLE EMPLOYEE
# ======================================================

def credit_gpf_interest(employee_id, year):

    interest = calculate_gpf_interest(employee_id, year)

    if interest <= 0:
        frappe.msgprint(f"No interest for {employee_id}")
        return

    posting_date = f"{year+1}-03-31"

    # Prevent duplicate (NO docstatus filter)
    exists = frappe.db.exists(
        "HRMS GPF Ledger",
        {
            "employee_id": employee_id,
            "transaction_type": "Interest Credit",
            "posting_date": posting_date
        }
    )

    if exists:
        frappe.msgprint("Interest already posted")
        return

    doc = frappe.get_doc({
        "doctype": "HRMS GPF Ledger",
        "employee_id": employee_id,
        "posting_date": posting_date,
        "transaction_type": "Interest Credit",
        "amount_currency": interest
            })

    doc.insert(ignore_permissions=True)

    # Update balances immediately
    rebuild_gpf_balances(employee_id)

    frappe.msgprint(f"Interest ₹{interest} credited")


# ======================================================
# CREDIT INTEREST — ALL EMPLOYEES
# ======================================================

def post_interest_for_all(year):

    employees = frappe.get_all("Employee", pluck="name")

    if not employees:
        frappe.log_error("No employees found", "GPF Interest")
        return

    for emp in employees:
        credit_gpf_interest(emp, year)


# ======================================================
# AUTO POST (SCHEDULER)
# ======================================================
def auto_post_interest():

    today = frappe.utils.getdate()

    # Completed financial year
    year = today.year - 1 if today.month >= 4 else today.year - 2

    frappe.enqueue(
        "nit_hrms.validate.gpf_intrest.post_interest_for_all",
        queue="long",
        timeout=6000,
        year=year
    )



# ======================================================
# MANUAL API (BUTTON / JS)
# ======================================================

@frappe.whitelist()
def post_interest(year=None):

    if not year:
        year = get_financial_year()

    year = int(year)

    post_interest_for_all(year)

    return f"GPF interest posted for FY {year}-{year+1}"
