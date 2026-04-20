# Copyright (c) 2026, VIPL

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, nowdate
from frappe.utils import add_months


def get_month_diff(start_date, end_date):
	return (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month) + 1


class BulkPayFixationTool(Document):

	@frappe.whitelist()
	def fetch_employees(self):

		self.set("employee_fixation", [])

		if not self.new_pay_commission:
			frappe.throw("Please select New Pay Commission")

		fitment_factor = frappe.db.get_value(
			"Pay Commission",
			self.new_pay_commission,
			"fitment_factor"
		) or 0

		multiplier = 1 + (fitment_factor / 100)

		emp_filters = {"status": "Active"}

		if self.department:
			emp_filters["department"] = self.department

		if self.pay_scale_id:
			emp_filters["custom_pay_scale"] = self.pay_scale_id

		employees = frappe.get_all(
			"Employee",
			filters=emp_filters,
			fields=["name", "employee_name"]
		)

		for emp in employees:

			ssa = frappe.get_all(
				"Salary Structure Assignment",
				filters={"employee": emp.name, "docstatus": 1},
				order_by="from_date desc",
				fields=["salary_structure", "base"],
				limit=1
			)

			if not ssa:
				continue

			old_basic = ssa[0].base or 0
			new_basic = int(round(old_basic * multiplier))

			self.append("employee_fixation", {
				"employee": emp.name,
				"employee_name": emp.employee_name,
				"cuurent_salary_structure": ssa[0].salary_structure,
				"old_basic": old_basic,
				"new_basic": new_basic,
				"status": "Pending",
				"total_arrear": 0
			})

		return self

	@frappe.whitelist()
	def calculate_fixation(self):

	
		if not self.employee_fixation:
			frappe.throw("No employees found")

		if not self.new_pay_commission:
			frappe.throw("Select Pay Commission")

		pc_doc = frappe.get_doc("Pay Commission", self.new_pay_commission)

		component_map = {
			row.salary_component: row.component_percent or 0
			for row in pc_doc.salary_component
		}

		for row in self.employee_fixation:

			old_basic = row.old_basic or 0
			new_basic = row.new_basic or 0

			ssa = frappe.get_all(
				"Salary Structure Assignment",
				filters={"employee": row.employee, "docstatus": 1},
				order_by="from_date desc",
				fields=["salary_structure"],
				limit=1
			)

			if not ssa:
				continue

			salary_structure = frappe.get_doc("Salary Structure", ssa[0].salary_structure)

			old_total = old_basic
			new_total = new_basic

			# ================================
			# 🔹 TOTAL (UNCHANGED - CORRECT)
			# ================================
			for comp in salary_structure.earnings:

				comp_doc = frappe.get_doc("Salary Component", comp.salary_component)

				if not comp_doc.statistical_component:
					continue

				old_percent = comp.amount or 0
				new_percent = component_map.get(comp.salary_component, old_percent)

				old_value = int(round(old_basic * old_percent / 100))
				new_value = int(round(new_basic * new_percent / 100))

				old_total += old_value
				new_total += new_value

			# ================================
			# 🔹 DATE RANGE (UNCHANGED)
			# ================================
			from_date = getdate(self.effective_date)
			to_date = getdate(self.arrear_till_date or frappe.utils.today())

			total_months = get_month_diff(from_date, to_date)
			if total_months < 0:
				total_months = 0

			arrear_cutoff = add_months(from_date, total_months - 1)

			arrear_months = get_month_diff(from_date, arrear_cutoff)
			if arrear_months < 0:
				arrear_months = 0

			# ================================
			# 🔹 ARREAR (KEEP SAME)
			# ================================
			diff = int(round(new_total - old_total))
			arrear = int(round(diff * total_months))


			old_da_percent = 0
			new_da_percent = 0

			for comp in salary_structure.earnings:
				if comp.salary_component == "DA Rate":
					old_da_percent = comp.amount or 0
					new_da_percent = component_map.get(comp.salary_component, old_da_percent)

			old_da = int(round(old_basic * old_da_percent / 100))
			new_da = int(round(new_basic * new_da_percent / 100))

			basic_da_diff = (new_basic + new_da) - (old_basic + old_da)

			pension_scheme = frappe.db.get_value(
				"Employee", row.employee, "custom_pension_scheme"
			) or ""

			monthly_dcps = int(basic_da_diff * 0.10)

			if pension_scheme == "CPF/NPS":
				dcps_arrear = monthly_dcps * arrear_months
			else:
				dcps_arrear = 0

			row.total_arrear = arrear
			row.dcps_arrear = dcps_arrear

		self.save(ignore_permissions=True)
		return self


	# PROCESS FIXATION
	# =========================================================
	@frappe.whitelist()
	def process_fixation(self):

		if self.workflow_state and self.workflow_state != "Approved":
			frappe.throw("Document must be Approved before processing")

		if getattr(self, "is_processed", 0):
			frappe.throw("Already processed")

		if not self.employee_fixation:
			frappe.throw("No employees found")

		if not self.new_pay_commission:
			frappe.throw("Select Pay Commission")

		if not self.effective_date:
			frappe.throw("Please select Effective Date")

		pc_doc = frappe.get_doc("Pay Commission", self.new_pay_commission)

		component_map = {
			row.salary_component: row.component_percent or 0
			for row in pc_doc.salary_component
		}

		updated = 0

		for row in self.employee_fixation:

			if not row.employee or not row.new_basic:
				continue

			ssa_list = frappe.get_all(
				"Salary Structure Assignment",
				filters={"employee": row.employee, "docstatus": 1},
				order_by="from_date desc",
				fields=["name", "salary_structure"],
				limit=1
			)

			if not ssa_list:
				continue

			old_ssa = frappe.get_doc("Salary Structure Assignment", ssa_list[0].name)

			old_ssa.cancel()

			new_ssa = frappe.copy_doc(old_ssa)

			new_ssa.base = row.new_basic
			new_ssa.from_date = self.effective_date

			salary_structure = frappe.get_doc("Salary Structure", new_ssa.salary_structure)

			for comp in salary_structure.earnings:

				component_name = comp.salary_component

				if component_name == "Basic Pay":
					comp.amount = row.new_basic
				else:
					comp.amount = component_map.get(component_name, comp.amount)

			salary_structure.save(ignore_permissions=True)

			new_ssa.insert(ignore_permissions=True)
			new_ssa.submit()

			row.status = "Done"
			updated += 1

		self.is_processed = 1
		self.save(ignore_permissions=True)
		frappe.msgprint(f"{updated} employees processed successfully")

	# CREATE ARREAR PAYMENT (NEW)
	# =========================================================
	@frappe.whitelist()
	def create_arrear_payment(self):

		if not getattr(self, "is_processed", 0):
			frappe.throw("Please process fixation first")

		if not self.arrear_payment_type:
			frappe.throw("Select Arrear Payment Type")

		created = 0

		for row in self.employee_fixation:

			if not row.total_arrear or row.total_arrear <= 0:
				continue

			# 🔹 TOTAL MONTHS
			total_months = get_month_diff(
				getdate(self.effective_date),
				getdate(self.arrear_till_date)
			)

			if total_months <= 0:
				frappe.throw("Invalid arrear period")

			# 🔹 MONTHLY VALUES
			monthly_arrear = row.total_arrear / total_months
			monthly_dcps = row.dcps_arrear / total_months

			# =====================================================
			# 🔥 CASE 1: LUMP SUM
			# =====================================================
			if self.arrear_payment_type == "Lump Sum":

				if not self.payroll_date:
					frappe.throw("Please select payroll date")

				frappe.get_doc({
					"doctype": "Additional Salary",
					"employee": row.employee,
					"salary_component": self.arrear_salary_component,
					"amount": round(row.total_arrear),
					"payroll_date": self.payroll_date,
					"company": self.company
				}).insert(ignore_permissions=True)

				pension_scheme = frappe.db.get_value(
					"Employee", row.employee, "custom_pension_scheme"
				) or ""

				if pension_scheme == "CPF/NPS" and row.dcps_arrear > 0:
					frappe.get_doc({
						"doctype": "Additional Salary",
						"employee": row.employee,
						"salary_component": "DCPS Arrear",
						"amount": round(row.dcps_arrear),
						"payroll_date": self.payroll_date,
						"company": self.company,
						"overwrite_salary_structure_amount": 0
					}).insert(ignore_permissions=True)

				created += 1

			# =====================================================
			# 🔥 CASE 2: INSTALLMENT (CORRECT LOGIC)
			# =====================================================
			elif self.arrear_payment_type == "Installment":

				if not self.installment_plan:
					frappe.throw("Please define Installment Plan")

				for plan in self.installment_plan:

					from_date = getdate(plan.from_month)
					to_date = getdate(plan.to_month)

					months = get_month_diff(from_date, to_date)

					if months <= 0:
						continue

					arrear_amount = round(monthly_arrear * months)
					dcps_amount = round(monthly_dcps * months)

					# 🔹 Arrear Entry
					frappe.get_doc({
						"doctype": "Additional Salary",
						"employee": row.employee,
						"salary_component": self.arrear_salary_component,
						"amount": arrear_amount,
						"payroll_date": plan.payroll_date,
						"company": self.company
					}).insert(ignore_permissions=True)

					# 🔹 DCPS Entry
					pension_scheme = frappe.db.get_value(
						"Employee", row.employee, "custom_pension_scheme"
					) or ""

					if pension_scheme == "CPF/NPS" and dcps_amount > 0:
						frappe.get_doc({
							"doctype": "Additional Salary",
							"employee": row.employee,
							"salary_component": "DCPS Arrear",
							"amount": dcps_amount,
							"payroll_date": plan.payroll_date,
							"company": self.company,
							"overwrite_salary_structure_amount": 0
						}).insert(ignore_permissions=True)

				created += 1

		frappe.msgprint(f"{created} arrear records created successfully")

@frappe.whitelist()
def export_arrear_excel(name):

	doc = frappe.get_doc("Bulk Pay Fixation Tool", name)

	from frappe.utils.xlsxutils import make_xlsx

	if not doc.employee_fixation:
		frappe.throw("No data to export.")

	data = []

	data.append([
		"Employee",
		"Employee Name",
		"Old Basic",
		"New Basic",
		"Arrear"
	])

	for row in doc.employee_fixation:
		data.append([
			row.employee,
			row.employee_name,
			row.old_basic,
			row.new_basic,
			row.total_arrear
		])

	xlsx_file = make_xlsx(data, "Arrear Report")

	frappe.response['filename'] = "Arrear_Report.xlsx"
	frappe.response['filecontent'] = xlsx_file.getvalue()
	frappe.response['type'] = 'binary'