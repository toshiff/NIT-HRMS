"""
Create custom fields for displaying suspension information in Salary Slip DocType.
Run this file via: bench execute nit_hrms.setup.create_suspension_fields.setup_salary_slip_fields
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def setup_salary_slip_fields():
	"""Create custom fields for suspension info in Salary Slip"""
	
	custom_fields = {
		"Salary Slip": [
			{
				"fieldname": "suspension_info_section",
				"label": "Suspension Information",
				"fieldtype": "Section Break",
				"insert_after": "leave_details",
				"collapsible": 1,
			},
			{
				"fieldname": "custom_suspension_status",
				"label": "Suspension Status",
				"fieldtype": "Data",
				"insert_after": "suspension_info_section",
				"read_only": 1,
				"description": "Shows whether employee is in suspension period or before suspension start",
			},
			{
				"fieldname": "custom_suspension_date",
				"label": "Suspension Date",
				"fieldtype": "Date",
				"insert_after": "custom_suspension_status",
				"read_only": 1,
				"description": "Date when the suspension or salary reduction started",
			},
			{
				"fieldname": "custom_suspension_deduction_pct",
				"label": "Suspension Deduction %",
				"fieldtype": "Float",
				"insert_after": "custom_suspension_date",
				"read_only": 1,
				"description": "Percentage of salary reduction due to suspension",
			},
			{
				"fieldname": "custom_active_assignment_base",
				"label": "Active Assignment Base Salary",
				"fieldtype": "Currency",
				"insert_after": "custom_suspension_deduction_pct",
				"read_only": 1,
				"options": "currency",
				"description": "Base salary from the active salary structure assignment",
			},
		]
	}
	
	try:
		create_custom_fields(custom_fields)
		frappe.db.commit()
		print("✅ Custom fields created successfully for Suspension Information in Salary Slip")
	except Exception as e:
		frappe.log_error(f"Error creating custom fields: {e}", "Suspension Fields Setup")
		print(f"❌ Error: {e}")

if __name__ == "__main__":
	setup_salary_slip_fields()
