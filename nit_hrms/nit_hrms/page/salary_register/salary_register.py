import frappe
from calendar import monthrange
import io
import openpyxl
from openpyxl.utils import get_column_letter


def fetch_salary_register_rows(company, from_date, to_date, department=None, designation=None, page=1, page_size=20):

    conditions = "ss.docstatus = 1 AND ss.company = %s AND ss.start_date BETWEEN %s AND %s"
    values = [company, from_date, to_date]

    if department:
        conditions += " AND ss.department = %s"
        values.append(department)

    if designation:
        conditions += " AND ss.designation = %s"
        values.append(designation)

    offset = (page - 1) * page_size

    slips = frappe.db.sql(f"""
        SELECT ss.name, ss.employee_name, ss.gross_pay, ss.net_pay
        FROM `tabSalary Slip` ss
        WHERE {conditions}
        ORDER BY ss.employee_name
        LIMIT %s OFFSET %s
    """, values + [page_size, offset], as_dict=True)

    if not slips:
        return [], [], [], []

    slip_names = [s.name for s in slips]

    # Fetch Salary Details for all slips
    salary_details = frappe.get_all(
        "Salary Detail",
        filters={"parent": ["in", slip_names]},
        fields=["parent", "parentfield", "salary_component", "amount", "idx"],
        order_by="idx asc"
    )

    # Fetch Salary Slip Loan rows
    loan_rows = frappe.get_all(
        "Salary Slip Loan",
        filters={"parent": ["in", slip_names]},
        fields=["parent", "loan", "total_payment"]
    )

    # Fetch Salary Component types
    salary_components = frappe.get_all(
        "Salary Component",
        fields=["name", "custom_is_loan_advance"]
    )

    component_map = {c.name: c.custom_is_loan_advance for c in salary_components}

    earnings_order = []
    deductions_order = []
    loans_order = []

    details_map = {}
    for d in salary_details:
        details_map.setdefault(d.parent, []).append(d)

    loan_parent_map = {}
    for l in loan_rows:
        loan_parent_map.setdefault(l.parent, []).append(l)

    results = []

    for slip in slips:

        earnings_map = {}
        deduction_map = {}
        loan_map = {}

        for d in details_map.get(slip.name, []):

            if d.parentfield == "earnings":

                earnings_map[d.salary_component] = d.amount

                if d.salary_component not in earnings_order:
                    earnings_order.append(d.salary_component)

            elif d.parentfield == "deductions":

                if component_map.get(d.salary_component):

                    loan_map[d.salary_component] = d.amount

                    if d.salary_component not in loans_order:
                        loans_order.append(d.salary_component)

                else:

                    deduction_map[d.salary_component] = d.amount

                    if d.salary_component not in deductions_order:
                        deductions_order.append(d.salary_component)

        for loan in loan_parent_map.get(slip.name, []):
            loan_map[loan.loan] = loan.total_payment

        results.append({
            "employee_name": slip.employee_name,
            "gross_pay": slip.gross_pay,
            "net_pay": slip.net_pay,
            "total_deductions": sum(deduction_map.values()),
            "total_loans": sum(loan_map.values()),
            "_earnings": earnings_map,
            "_deductions": deduction_map,
            "_loans": loan_map
        })

    return results, earnings_order, deductions_order, loans_order


@frappe.whitelist()
def get_salary_register_data(company=None, month=None, year=None, department=None, designation=None, page=1, page_size=20):

    month = int(month)
    year = int(year)
    page = int(page)
    page_size = int(page_size)

    last_day = monthrange(year, month)[1]

    from_date = f"{year}-{str(month).zfill(2)}-01"
    to_date = f"{year}-{str(month).zfill(2)}-{last_day}"

    rows, earnings_order, deductions_order, loans_order = fetch_salary_register_rows(
        company, from_date, to_date, department, designation, page, page_size
    )

    # Total records for pagination
    conditions = {"docstatus": 1, "company": company}

    if department:
        conditions["department"] = department

    if designation:
        conditions["designation"] = designation

    total_results = frappe.db.count(
        "Salary Slip",
        {
            **conditions,
            "start_date": ["between", [from_date, to_date]]
        }
    )

    return {
        "results": rows,
        "total_results": total_results,
        "earnings_order": earnings_order,
        "deductions_order": deductions_order,
        "loans_order": loans_order
    }


@frappe.whitelist()
def export_salary_register_excel(company=None, month=None, year=None, department=None, designation=None):

    month = int(month)
    year = int(year)

    last_day = monthrange(year, month)[1]

    from_date = f"{year}-{str(month).zfill(2)}-01"
    to_date = f"{year}-{str(month).zfill(2)}-{last_day}"

    data, earnings_order, deductions_order, loans_order = fetch_salary_register_rows(
        company, from_date, to_date, department, designation, 1, 100000
    )

    if not data:
        frappe.throw("No data found")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Salary Register"

    headers = (
        ["Employee"] +
        earnings_order +
        deductions_order +
        loans_order +
        ["Gross Pay", "Total Deductions", "Total Loans", "Net Pay"]
    )

    ws.append(headers)

    for r in data:
        ws.append(
            [r["employee_name"]] +
            [r["_earnings"].get(h, 0) for h in earnings_order] +
            [r["_deductions"].get(h, 0) for h in deductions_order] +
            [r["_loans"].get(h, 0) for h in loans_order] +
            [r["gross_pay"], r["total_deductions"], r["total_loans"], r["net_pay"]]
        )

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 18

    stream = io.BytesIO()
    wb.save(stream)

    frappe.local.response.filename = "Salary_Register.xlsx"
    frappe.local.response.filecontent = stream.getvalue()
    frappe.local.response.type = "download"