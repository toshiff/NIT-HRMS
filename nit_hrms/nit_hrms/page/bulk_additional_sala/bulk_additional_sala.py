import frappe
from frappe.utils.file_manager import get_file
from openpyxl import load_workbook, Workbook

@frappe.whitelist()
def upload_additional_salary(company, payroll_date, salary_component, file_url):

    # get file document
    file_doc = frappe.get_doc("File", {"file_url": file_url})

    file_path = file_doc.get_full_path()

    wb = load_workbook(file_path)

    sheet = wb.active

    created = 0
    errors = []

    for row in sheet.iter_rows(min_row=2, values_only=True):

        employee = row[0]
        amount = row[1]

        if not employee:
            continue

        try:

            doc = frappe.get_doc({
                "doctype": "Additional Salary",
                "employee": employee,
                "salary_component": salary_component,
                "amount": amount,
                "payroll_date": payroll_date,
                "company": company
            })

            doc.insert(ignore_permissions=True)
            doc.submit()

            created += 1

        except Exception as e:
            errors.append(f"{employee}: {str(e)}")

    frappe.db.commit()

    return {
        "created_records": created,
        "errors": errors
    }


# -----------------------------------------
# Download Template
# -----------------------------------------


@frappe.whitelist()
def download_template():

    wb = Workbook()
    ws = wb.active

    ws.append(["Employee", "Amount"])

    file_path = frappe.get_site_path(
        "private", "files", "additional_salary_template.xlsx"
    )

    wb.save(file_path)

    with open(file_path, "rb") as f:

        frappe.local.response.filename = "additional_salary_template.xlsx"
        frappe.local.response.filecontent = f.read()
        frappe.local.response.type = "download"