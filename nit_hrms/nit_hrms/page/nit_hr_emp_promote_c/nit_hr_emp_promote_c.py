import frappe
from frappe import _
import openpyxl
from io import BytesIO
from nit_hrms.nit_hrms.utils.nit_hrms_controller import nit_hrms_log_error

def build_base_filters(**kwargs):
    filters = {"docstatus": 0}

    if kwargs.get("company"):
        filters["company"] = kwargs["company"]

    if kwargs.get("promotion_cycle_name"):
        filters["employee_promotion_cycle"] = kwargs["promotion_cycle_name"]

    ui_state = kwargs.get("workflow_state")

    if ui_state and ui_state != "All":
        state_list = WORKFLOW_STATE_MAP.get(ui_state)

        if state_list:
            if len(state_list) == 1:
                filters["workflow_state"] = state_list[0]
            else:
                filters["workflow_state"] = ["in", state_list]

    return filters

WORKFLOW_STATE_MAP = {
    "All": None,

    "Submitted": ["Submitted"],

    "Approved": ["Approved"],

    "Rejected": ["Rejected"],

    "On Hold": [
        "On Hold Executive Officer",
        "On Hold by Establishment Officer",
        "On Hold By GM",
        "On Hold By Honorable Chairman"
    ],

    "In Progress": [
        "Forwarded to Establishment Officer",
        "Forwarded to Executive Officer",
        "Forwarded to General Manager",
        "Forwarded to Chairman"
    ]
}
@frappe.whitelist()
def get_employee_promotion(page=1, page_size=20, export_to_excel=False, **kwargs):
    try:
        page = int(page or 1)
        page_size = int(page_size or 20)
        export_to_excel = frappe.parse_json(export_to_excel)

        promotion_filters = build_base_filters(**kwargs)

        fields = [
            "name",
            "company",
            "employee_promotion_cycle",
            "promotion_cycle_name",
            "promotion_cycle_year",
            "effective_date",
            "workflow_state",
            "meeting_date"
        ]

        start = 0 if export_to_excel else (page - 1) * page_size
        limit_page_length = None if export_to_excel else page_size

        results = frappe.get_list(
            "Employee Promotion Cycle",
            filters=promotion_filters,
            fields=fields,
            limit_start=start,
            limit_page_length=limit_page_length,
            order_by="modified DESC",
        )

        if not results:
            return {"results": [], "total_results": 0}

        if export_to_excel:
            return generate_excel_report("Employee Promotion Cycle", results)

        total_results = frappe.db.count("Employee Promotion Cycle", filters=promotion_filters)

        return {
            "results": results,
            "total_results": min(total_results, 500)
        }

    except Exception as e:
        nit_hrms_log_error(
            f"get_employee_promotion: {str(e)}",
            frappe.get_traceback()
        )
        frappe.throw(_("Something went wrong while fetching Employee Promotion data."))

def generate_excel_report(report_type, report_data):
    if not report_data:
        frappe.throw(_("No data available for report generation"))

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = (f"{report_type} Report")[:31]

    headers = [
        "Organization", "Promotion Cycle", "Year", "Effective Date", "Meeting Date", "Status"
    ]
    sheet.append(headers)
    for row in report_data:
        sheet.append([
            row.get("company", ""),
            row.get("promotion_cycle_name", ""),
            row.get("promotion_cycle_year", ""),
            row.get("effective_date", ""),
            row.get("meeting_date", ""),
            row.get("workflow_state", "")
        ])

    excel_file = BytesIO()
    workbook.save(excel_file)
    excel_file.seek(0)

    filename = f"{report_type}_report.xlsx".replace(" ", "_")

    frappe.local.response.filename = filename
    frappe.local.response.filecontent = excel_file.getvalue()
    frappe.local.response.type = "binary"
    frappe.local.response.mime_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )