 
import frappe
from datetime import datetime
from frappe import _
import openpyxl
from io import BytesIO
from frappe.utils.pdf import get_pdf
 
def build_base_filters(**kwargs):
    filters = {"docstatus": 0}

    if kwargs.get("appraisal_year"):
        filters["appraisal_report_for_period"] = kwargs["appraisal_year"]

    if kwargs.get("employee_id"):
        filters["employee_id"] = kwargs["employee_id"]

    if kwargs.get("department"):
        filters["department"] = kwargs["department"]

    status = kwargs.get("status")
    if status and status not in ("null", "None", "All", ""):
        filters["workflow_state"] = status

    return filters

@frappe.whitelist()
def get_appraisal_details(page=1, page_size=20, export_to_excel=False, **kwargs):
	try:
		page = int(page)
		page_size = int(page_size)

		appraisal_filters = build_base_filters(**kwargs)

		fields = [
			'name', 'appraisal_report_for_period', 'employee_id', 'employee_name', 'department', 'date_of_joining', 'employee_grade', 'workflow_state'
		]

		start = 0 if export_to_excel else (page - 1) * page_size
		limit_page_length = None if export_to_excel else page_size

		all_applicants = frappe.get_list(
			"Performance Appraisal Report",
			filters=appraisal_filters,
			fields=fields,
			limit_start=start,
			limit_page_length=limit_page_length,
			order_by="modified DESC",
		)

		results = [
			{field: applicant.get(field) for field in fields}
			for applicant in all_applicants
		]

		if export_to_excel:
			return generate_excel_report("Performance Appraisal Report", results, appraisal_filters)

		total_results = frappe.db.count("Performance Appraisal Report", filters=appraisal_filters)
		return {
			"results": results,
			"total_results": min(total_results, 500)
		}

	except Exception as e:
		frappe.throw(_("Error fetching data: {0}").format(str(e)))
 
def generate_excel_report(report_type,report_data, filters=None):
	"""
	Generate an Excel report for applicants and trigger file download.
	"""
	if not report_data:
		raise ValueError(frappe._("No data available for report generation"))

	workbook = openpyxl.Workbook()
	sheet = workbook.active
	sheet.title = f"{report_type.capitalize()} Report"
	headers = {
		"Performance Appraisal Report": [
			"Appraisal ID","Employee Id", "Employee Name", "Department", "Employee Grade", "Status"
		]
	}
	sheet.append(headers[report_type])

	for row in report_data:
		sheet.append([
			row.get("name"), row.get("employee_id"), row.get("employee_name"), row.get("department"), 
			row.get("employee_grade"),row.get("workflow_state")
		])


	excel_file = BytesIO()
	workbook.save(excel_file)
	excel_file.seek(0)

	frappe.local.response.filename = f"{report_type}_report.xlsx"
	frappe.local.response.filecontent = excel_file.read()
	frappe.local.response.type = "binary"
	frappe.local.response["Content-Disposition"] = f"attachment; filename={frappe.local.response.filename}"
	frappe.local.response.mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
	frappe.local.response.type = "download"
	return