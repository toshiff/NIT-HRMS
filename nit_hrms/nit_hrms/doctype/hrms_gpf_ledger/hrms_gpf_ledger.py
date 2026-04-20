import frappe
from frappe.model.document import Document

class HRMSGPFLedger(Document):

    def before_submit(self):

        amt = self.amount_currency or 0

        if amt <= 0:
            frappe.throw("Amount must be greater than zero")

        if self.transaction_type in get_deductions():

            prev = get_previous_balance(
                self.employee_id,
                self.posting_date,
                self.name
            )

            if amt > prev:
                frappe.throw("Insufficient GPF balance")

    def on_submit(self):

        rebuild_gpf_balances(self.employee_id)



def get_additions():
    return [
        "Opening Balance",
        "Subscription",
        "Employer Contribution",
        "Advance Recovery",
        "Interest Credit",
        "Correction (+)",
        "Transfer In"
    ]


def get_deductions():
    return [
        "Refundable Advance",
        "Non-Refundable Withdrawal",
        "Final Settlement",
        "Correction (-)",
        "Transfer Out"
    ]


def get_previous_balance(employee_id, posting_date, current_name=None):

    last = frappe.db.sql("""
        SELECT balance
        FROM `tabHRMS GPF Ledger`
        WHERE employee_id = %s
        AND docstatus = 1
        AND posting_date <= %s
        AND (%s IS NULL OR name != %s)
        ORDER BY posting_date DESC, creation DESC
        LIMIT 1
    """, (employee_id, posting_date, current_name, current_name))

    if last:
        return last[0][0] or 0

    return frappe.db.get_value(
        "Employee",
        employee_id,
        "custom_gpf_opening_balance"
    ) or 0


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

    balance = 0   

    additions = get_additions()
    deductions = get_deductions()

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





def ensure_opening_balance_entry(employee_id):

    exists = frappe.db.exists(
        "HRMS GPF Ledger",
        {
            "employee_id": employee_id,
            "transaction_type": "Opening Balance",
        }
    )

    if exists:
        return

    opening = frappe.db.get_value(
        "Employee",
        employee_id,
        "custom_gpf_opening_balance"
    ) or 0

    if opening <= 0:
        return

    frappe.get_doc({
        "doctype": "HRMS GPF Ledger",
        "employee_id": employee_id,
        "posting_date": frappe.utils.today(),
        "transaction_type": "Opening Balance",
        "amount_currency": opening
    }).insert(ignore_permissions=True)
