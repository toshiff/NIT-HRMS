import frappe
from frappe.utils.pdf import get_pdf
import zipfile
import io

@frappe.whitelist()
def download_salary_slip_pdf(docname):
    doc = frappe.get_doc("Salary Slip", docname)

    if doc.docstatus != 1:
        frappe.throw("Submit Salary Slip before downloading.")

    normal_deductions = []
    structure_loan_components = []
    loan_emi_components = {}

    total_normal_deduction = 0
    total_structure_loans = 0
    total_normal_deduction = 0
    total_structure_loans = 0
    dcps_amount = 0
    dcps_arrear = 0

    for d in doc.deductions:
        if d.salary_component == "DCPS":
            dcps_amount = d.amount or 0
        elif d.salary_component == "DCPS Arrear":
            dcps_arrear = d.amount or 0

    merged_dcps = dcps_amount + dcps_arrear


    for d in doc.deductions:
        is_loan = frappe.db.get_value(
            "Salary Component", d.salary_component, "custom_is_loan_advance"
        )

        if is_loan:
            structure_loan_components.append({
                "salary_component": d.salary_component,
                "amount": d.amount
            })
            total_structure_loans += d.amount

        else:
            if d.salary_component == "DCPS":
                normal_deductions.append({
                    "salary_component": "DCPS",
                    "amount": merged_dcps
                })
                total_normal_deduction += merged_dcps

            elif d.salary_component == "DCPS Arrear":
                continue

            else:
                normal_deductions.append(d)
                total_normal_deduction += d.amount

    total_emi_loans = 0
    for row in doc.loans:
        loan = frappe.get_doc("Loan", row.loan)
        product = frappe.get_doc("Loan Product", loan.loan_product)
        category = frappe.get_doc("Loan Category", product.loan_category)

        salary_component = category.custom_salary_component
        loan_emi_components[salary_component] = row.total_payment
        total_emi_loans += row.total_payment

    grand_total_loans = total_structure_loans + total_emi_loans

    corrected_net_pay = doc.gross_pay - total_normal_deduction - grand_total_loans

    html = frappe.render_template(
        "nit_hrms/templates/print_format/salary_slip.html",
        {
            "doc": doc,
            "normal_deductions": normal_deductions,
            "structure_loan_components": structure_loan_components,
            "loan_emi_components": loan_emi_components,
            "total_deductions": total_normal_deduction,
            "total_loans": grand_total_loans,
            "corrected_net_pay": corrected_net_pay
        }
    )

    pdf = get_pdf(
        html,
        {
            "orientation": "Landscape",
            "page-size": "A4",
            "margin-top": "10mm",
            "margin-bottom": "10mm",
            "margin-left": "10mm",
            "margin-right": "10mm",
        }
    )

    frappe.local.response.filename = f"Salary_Slip_{doc.name}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "download"



@frappe.whitelist()
def download_bulk_salary_slips(department=None, month=None, year=None):
    filters = {"docstatus": 1}

    if department:
        filters["department"] = department

    if month and year:
        filters["start_date"] = ["between", [f"{year}-{month}-01", f"{year}-{month}-31"]]

    slips = frappe.get_all("Salary Slip", filters=filters, pluck="name")

    if not slips:
        frappe.throw(_("No submitted Salary Slips found."))

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for slip_name in slips:
            doc = frappe.get_doc("Salary Slip", slip_name)

            normal_deductions = []
            structure_loan_components = []
            loan_emi_components = {}

            total_normal_deduction = 0
            total_structure_loans = 0
            dcps_amount = 0
            dcps_arrear = 0

            for d in doc.deductions:
                if d.salary_component == "DCPS":
                    dcps_amount = d.amount or 0
                elif d.salary_component == "DCPS Arrear":
                    dcps_arrear = d.amount or 0

            merged_dcps = dcps_amount + dcps_arrear

        for d in doc.deductions:
            is_loan = frappe.db.get_value(
                "Salary Component", d.salary_component, "custom_is_loan_advance"
            )

            if is_loan:
                structure_loan_components.append({
                    "salary_component": d.salary_component,
                    "amount": d.amount
                })
                total_structure_loans += d.amount

            else:
                if d.salary_component == "DCPS":
                    normal_deductions.append({
                        "salary_component": "DCPS",
                        "amount": merged_dcps
                    })
                    total_normal_deduction += merged_dcps

                elif d.salary_component == "DCPS Arrear":
                    continue

                else:
                    normal_deductions.append(d)
                    total_normal_deduction += d.amount

            total_emi_loans = 0
            for row in doc.loans:
                loan = frappe.get_doc("Loan", row.loan)
                product = frappe.get_doc("Loan Product", loan.loan_product)
                category = frappe.get_doc("Loan Category", product.loan_category)

                salary_component = category.custom_salary_component
                loan_emi_components[salary_component] = row.total_payment
                total_emi_loans += row.total_payment

            total_loans = total_structure_loans + total_emi_loans
            corrected_net_pay = doc.gross_pay - total_normal_deduction - total_loans

            html = frappe.render_template(
                "nit_hrms/templates/print_format/salary_slip.html",
                {
                    "doc": doc,
                    "normal_deductions": normal_deductions,
                    "structure_loan_components": structure_loan_components,
                    "loan_emi_components": loan_emi_components,
                    "total_deductions": total_normal_deduction,
                    "total_loans": total_loans,
                    "corrected_net_pay": corrected_net_pay
                }
            )

            pdf = get_pdf(html, {"orientation": "Landscape"})
            zip_file.writestr(f"{doc.employee_name}_{doc.name}.pdf", pdf)

    zip_buffer.seek(0)

    frappe.local.response.filename = "Salary_Slips.zip"
    frappe.local.response.filecontent = zip_buffer.getvalue()
    frappe.local.response.type = "download"
