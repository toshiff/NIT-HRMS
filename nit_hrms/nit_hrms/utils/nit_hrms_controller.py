
import frappe


def nit_hrms_log_error(method=None, error=None, primary_id=None, error_type= "Method"):
	"""Log error to NIT HRMS Error Log"""

	nit_hrms_log_error = frappe.get_doc(
		doctype="NIT HRMS Error Log",
		error=error,
		method=method,
		primary_id=primary_id,
		error_type=error_type
	)

	nit_hrms_log_error.flags.ignore_permissions = True
	nit_hrms_log_error.insert()