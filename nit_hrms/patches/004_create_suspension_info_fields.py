"""
Migration patch to create custom fields for suspension information display
in Salary Slip DocType.

To run: bench migrate
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def execute():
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
				"description": "Shows whether employee is in suspension period or before suspension",
			},
			{
				"fieldname": "custom_suspension_date",
				"label": "Suspension Start Date",
				"fieldtype": "Date",
				"insert_after": "custom_suspension_status",
				"read_only": 1,
				"description": "Date when suspension/salary reduction started",
			},
			{
				"fieldname": "custom_suspension_deduction_pct",
				"label": "Suspension Deduction %",
				"fieldtype": "Float",
				"insert_after": "custom_suspension_date",
				"read_only": 1,
				"description": "Percentage salary reduction due to suspension",
			},
			{
				"fieldname": "custom_active_assignment_base",
				"label": "Active Assignment Base Salary",
				"fieldtype": "Currency",
				"insert_after": "custom_suspension_deduction_pct",
				"read_only": 1,
				"options": "currency",
				"description": "Base salary from active salary structure assignment",
			},
			{
				"fieldname": "custom_hra_fixed_from_original_base",
				"label": "HRA Fixed",
				"fieldtype": "Check",
				"insert_after": "custom_active_assignment_base",
				"read_only": 1,
				"description": "Internal flag: HRA has been calculated from original base and should not be recalculated",
			},
		]
	}
	
	create_custom_fields(custom_fields)
	frappe.db.commit()
