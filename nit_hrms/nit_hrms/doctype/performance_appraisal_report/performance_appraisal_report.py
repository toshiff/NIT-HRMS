# Copyright (c) 2026, VIPL and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from nit_hrms.nit_hrms.utils.hierarchy import validate_employee_hierarchy


class PerformanceAppraisalReport(Document):

	def validate(self):

		reference_employee = self.employee_id
		
		for row in self.details_of_reporting_reviewing_officer:

			if row.name1:
				validate_employee_hierarchy(
					row.name1,
					reference_employee
				)



