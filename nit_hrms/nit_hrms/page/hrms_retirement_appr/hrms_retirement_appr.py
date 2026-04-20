import frappe
from frappe import _
import openpyxl
from io import BytesIO


def build_filters(**kwargs):

    filters = {"docstatus": 0}

    if kwargs.get("company"):
        filters["company"] = kwargs["company"]

    if kwargs.get("department"):
        filters["department"] = kwargs["department"]

    if kwargs.get("employee_id"):
        filters["employee_id"] = kwargs["employee_id"]

    if kwargs.get("workflow_state") and kwargs["workflow_state"] != "All":
        filters["workflow_state"] = kwargs["workflow_state"]

    return filters


@frappe.whitelist()
def get_retirement_cases(page=1, page_size=20, export_to_excel=False, **kwargs):

    page = int(page or 1)
    page_size = int(page_size or 20)
    export_to_excel = frappe.parse_json(export_to_excel)

    filters = build_filters(**kwargs)

    fields = [
        "name",
        "employee_id",
        "employee_name",
        "department",
        "retirement_date",
        "workflow_state"
    ]

    start = 0 if export_to_excel else (page - 1) * page_size
    limit = None if export_to_excel else page_size

    results = frappe.get_list(
        "HRMS Retirement Case",
        filters=filters,
        fields=fields,
        limit_start=start,
        limit_page_length=limit,
        order_by="modified DESC"
    )

    if export_to_excel:
        return generate_excel(results)

    total = frappe.db.count("HRMS Retirement Case", filters)

    return {
        "results": results,
        "total_results": min(total, 500)
    }


# ---------- Excel Export ----------

def generate_excel(data):

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Retirement Cases"

    headers = [
        "Retirement Case ID",
        "Employee ID",
        "Employee Name",
        "Department",
        "Retirement Date",
        "Status"
    ]

    ws.append(headers)

    for row in data:
        ws.append([
            row.get("name"),
            row.get("employee_id"),
            row.get("employee_name"),
            row.get("department"),
            row.get("retirement_date"),
            row.get("workflow_state")
        ])

    file = BytesIO()
    wb.save(file)
    file.seek(0)

    frappe.local.response.filename = "Retirement_Case_Report.xlsx"
    frappe.local.response.filecontent = file.getvalue()
    frappe.local.response.type = "binary"
    frappe.local.response.mime_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )