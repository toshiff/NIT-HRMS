import frappe
from frappe import _
import openpyxl
from io import BytesIO


@frappe.whitelist()
def get_trust_society_report(company=None, month=None, year=None, page=1, page_size=20, export=None):

    month_map = {
        "January":1,"February":2,"March":3,"April":4,
        "May":5,"June":6,"July":7,"August":8,
        "September":9,"October":10,"November":11,"December":12
    }

    month = month_map.get(month)

    page = int(page or 1)
    page_size = int(page_size or 20)
    export = frappe.parse_json(export)

    start = (page - 1) * page_size


    # ---------------- Base Query ----------------

    query = """
        SELECT
            employee,
            employee_name,

            SUM(CASE
                WHEN salary_component = 'Trust Society Principle'
                THEN amount ELSE 0 END) as principal,

            SUM(CASE
                WHEN salary_component = 'Trust Society Interest'
                THEN amount ELSE 0 END) as interest,

            SUM(CASE
                WHEN salary_component = 'Trust Society Contribution'
                THEN amount ELSE 0 END) as subscription

        FROM `tabAdditional Salary`

        WHERE
            company = %(company)s
            AND MONTH(payroll_date) = %(month)s
            AND YEAR(payroll_date) = %(year)s
            AND docstatus = 1

        GROUP BY employee
    """


    # Add LIMIT only if NOT exporting
    if not export:
        query += " LIMIT %(start)s, %(page_size)s"


    data = frappe.db.sql(
        query,
        {
            "company": company,
            "month": month,
            "year": year,
            "start": start,
            "page_size": page_size
        },
        as_dict=1
    )


    # ---------------- Totals ----------------

    total_principal = 0
    total_interest = 0
    total_subscription = 0

    for d in data:

        d["total"] = d.principal + d.interest + d.subscription

        total_principal += d.principal
        total_interest += d.interest
        total_subscription += d.subscription


    # ---------------- Excel Export ----------------

    if export:
        return generate_excel_report(data)


    # ---------------- Total Records ----------------

    total_records = frappe.db.sql("""
        SELECT COUNT(DISTINCT employee)
        FROM `tabAdditional Salary`
        WHERE
            company = %(company)s
            AND MONTH(payroll_date) = %(month)s
            AND YEAR(payroll_date) = %(year)s
            AND docstatus = 1
    """,
    {
        "company": company,
        "month": month,
        "year": year
    })[0][0]


    return {
        "results": data,
        "total": total_records,
        "total_principal": total_principal,
        "total_interest": total_interest,
        "total_subscription": total_subscription
    }


# ---------------------------------------------------------
# Excel Generator
# ---------------------------------------------------------

def generate_excel_report(report_data):

    if not report_data:
        frappe.throw(_("No data available for report generation"))

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Trust Society Report"

    headers = [
        "Employee",
        "Employee Name",
        "Principal",
        "Interest",
        "Subscription",
        "Total"
    ]

    sheet.append(headers)

    for row in report_data:

        sheet.append([
            row.get("employee", ""),
            row.get("employee_name", ""),
            row.get("principal", 0),
            row.get("interest", 0),
            row.get("subscription", 0),
            row.get("total", 0)
        ])


    excel_file = BytesIO()
    workbook.save(excel_file)
    excel_file.seek(0)

    frappe.local.response.filename = "Trust_Society_Report.xlsx"
    frappe.local.response.filecontent = excel_file.getvalue()
    frappe.local.response.type = "binary"
    frappe.local.response.mime_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )