import frappe
from frappe.utils import getdate, add_days, flt, formatdate
from datetime import datetime

def adjust_ssa_from_date_to_month_start(doc, method=None):

    print("HOOK TRIGGERED")

    if not doc.employee:
        return

    status = frappe.db.get_value("Employee", doc.employee, "status")
    print("STATUS:", status)

    if status != "Active":
        return

    start_date = getdate(doc.start_date)
    end_date = getdate(doc.end_date)

    assignments = frappe.db.sql("""
        SELECT name, from_date
        FROM `tabSalary Structure Assignment`
        WHERE employee = %s
        AND docstatus != 2
        AND from_date <= %s
    """, (doc.employee, end_date), as_dict=True)

    print("Assignments:", assignments)

    for asg in assignments:
        from_date = getdate(asg.from_date)
        month_start = from_date.replace(day=1)

        if from_date == month_start:
            continue

        duplicate = frappe.db.exists(
            "Salary Structure Assignment",
            {
                "employee": doc.employee,
                "from_date": month_start,
                "name": ["!=", asg.name]
            }
        )

        if duplicate:
            print("Duplicate found, skipping")
            continue

        print(f"Updating {asg.name} → {month_start}")

        frappe.db.set_value(
            "Salary Structure Assignment",
            asg.name,
            "from_date",
            month_start
        )
# =====================================================
# RESTORE HRA AFTER FRAPPE'S RECALCULATION
# =====================================================

def restore_hra_amount_after_frappe_calculation(doc, method=None):
	"""
	After Frappe recalculates components in validate(), restore the correct HRA 
	for suspended employees. This runs AFTER Frappe's component recalculation.
	
	Flow:
	1. Frappe's validate() runs, recalculates all components including HRA
	2. This function runs LAST in validate hooks
	3. We detect if this is a suspended employee with an HRA that was recalculated
	4. We restore the HRA to what it should be (based on ORIGINAL base salary)
	"""
	
	if not doc.employee:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	if employee.status != "Suspended":
		return
	
	# GET ORIGINAL BASE (FIRST EVER ASSIGNMENT)
	original_assignment = frappe.get_all(
		"Salary Structure Assignment",
		filters={
			"employee": doc.employee,
			"docstatus": 1
		},
		fields=["name", "base", "from_date"],
		order_by="from_date asc",
		limit=1
	)
	
	if not original_assignment:
		return
	
	original_base = original_assignment[0].base
	
	# Validate that original_base is actually a numeric base salary value
	if not original_base or original_base < 100:
		return
	
	# GET HRA RATE FROM CURRENT STRUCTURE
	try:
		structure = frappe.get_doc("Salary Structure", doc.salary_structure)
	except:
		return
	
	hra_rate = 0
	for comp in structure.earnings:
		if comp.salary_component == "HRA Rate":
			hra_rate = comp.amount
			break
	
	if not hra_rate or hra_rate <= 0:
		return
	
	# CALCULATE CORRECT HRA FROM ORIGINAL BASE
	correct_hra_amount = flt((original_base * hra_rate) / 100, 2)
	
	# Find HRA in doc.earnings and update if it was recalculated
	for comp in doc.earnings:
		if comp.salary_component == "House Rent Allowance":
			# If the current amount doesn't match what it should be, fix it
			if flt(comp.amount, 2) != correct_hra_amount:
				comp.amount = correct_hra_amount
				comp.default_amount = correct_hra_amount
				# Ensure formula is cleared
				comp.formula = None
				comp.amount_based_on_formula = 0
			break


# =====================================================
# VALIDATE SALARY SLIP ASSIGNMENT FOR SUSPENDED EMPLOYEES
# =====================================================

def validate_salary_slip_assignment(doc, method=None):
	"""
	Handle salary slip validation for suspended employees with multiple assignments.
	When an employee is suspended and has multiple salary structure assignments 
	for different parts of the month, intelligently select the correct structure.
	"""
	
	if not doc.employee:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	# Only apply custom logic for suspended employees
	if employee.status != "Suspended":
		return
	
	actual_start_date = getdate(doc.actual_start_date)
	
	# Get all assignments that overlap with this salary slip period
	# Try with custom_is_active first, fall back to all if field doesn't exist
	try:
		assignments = frappe.get_all(
			"Salary Structure Assignment",
			filters={
				"employee": doc.employee,
				"docstatus": 1,
				"custom_is_active": 1  # Check custom active status if field exists
			},
			fields=["name", "salary_structure", "from_date", "custom_to_date", "base"],
			order_by="from_date asc"
		)
	except:
		# Fallback if custom_is_active field doesn't exist
		assignments = frappe.get_all(
			"Salary Structure Assignment",
			filters={
				"employee": doc.employee,
				"docstatus": 1,
			},
			fields=["name", "salary_structure", "from_date", "custom_to_date", "base"],
			order_by="from_date asc"
		)
	
	if not assignments:
		return
	
	# For suspended employees, prioritize the MOST RECENT active assignment
	# This ensures we use the current suspension-reduced salary structure
	# rather than the previous full-salary structure
	
	# First, filter to assignments that start on or before salary slip end date
	salary_slip_end = getdate(doc.end_date) if hasattr(doc, 'end_date') else actual_start_date
	
	valid_assignments = []
	for assignment in assignments:
		assignment_from = getdate(assignment.from_date)
		assignment_to = getdate(assignment.custom_to_date) if assignment.custom_to_date else salary_slip_end
		
		# Include if assignment starts before/on salary slip end date
		if assignment_from <= salary_slip_end:
			valid_assignments.append(assignment)
	
	if not valid_assignments:
		valid_assignments = assignments
	
	# Use the most recent assignment (last in the list since ordered by from_date asc)
	covering_assignment = valid_assignments[-1] if valid_assignments else None
	
	if covering_assignment:
		doc.salary_structure = covering_assignment.salary_structure
		
		# Pre-fetch the assignment details to prevent re-lookup failure
		assignment_dict = frappe.db.get_value(
			"Salary Structure Assignment",
			covering_assignment.name,
			"*",
			as_dict=True
		)
		
		# Store in the internal cache to prevent second lookup
		doc._salary_structure_assignment = assignment_dict
		doc._salary_structure_assignment_fixed = True
		doc._assignment_name = covering_assignment.name


def handle_multi_assignment_prorated_salary(doc, method=None):
	"""
	For suspended employees with multiple assignments within the salary slip period,
	calculate prorated salary based on which assignment is active on each day.
	"""
	
	if not doc.employee or doc.docstatus != 0:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	if employee.status != "Suspended" or not getattr(doc, '_salary_structure_assignment_fixed', False):
		return
	
	start_date = getdate(doc.start_date)
	end_date = getdate(doc.end_date)
	
	# Get all assignments covering this period
	assignments = frappe.get_all(
		"Salary Structure Assignment",
		filters={
			"employee": doc.employee,
			"docstatus": 1,
		},
		fields=["name", "salary_structure", "from_date", "custom_to_date", "base"],
		order_by="from_date asc"
	)
	
	if len(assignments) <= 1:
		return
	
	# Group days by assignment
	assignment_days = {}
	current_date = start_date
	
	while current_date <= end_date:
		for assignment in assignments:
			assignment_from = getdate(assignment.from_date)
			assignment_to = getdate(assignment.custom_to_date) if assignment.custom_to_date else end_date
			
			if assignment_from <= current_date <= assignment_to:
				if assignment.name not in assignment_days:
					assignment_days[assignment.name] = {
						'count': 0,
						'structure': assignment.salary_structure,
						'base': assignment.base
					}
				assignment_days[assignment.name]['count'] += 1
				break
		
		current_date = add_days(current_date, 1)
	
	# Store for reference in HRA calculation
	doc._assignment_days_map = assignment_days


# =====================================================
# BACKUP FOR SALARY STRUCTURE ASSIGNMENT (PREVENT LOSS DURING PROCESSING)
# =====================================================

def backup_salary_assignment_for_suspended_emp(doc, method=None):
	"""
	Backup the salary structure assignment for suspended employees 
	to prevent it from being lost during salary structure processing.
	Also handles the case where custom_to_date and custom_is_active fields exist.
	"""
	
	if not doc.employee:
		return
	
	# If already cached from earlier hook, we're good
	if hasattr(doc, '_salary_structure_assignment') and doc._salary_structure_assignment:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	# Only work with suspended employees
	if employee.status != "Suspended":
		return
	
	actual_start_date = getdate(doc.actual_start_date)
	
	# Try to find with custom fields first
	try:
		assignment = frappe.db.get_value(
			"Salary Structure Assignment",
			{
				"employee": doc.employee,
				"from_date": ("<=", actual_start_date),
				"docstatus": 1,
				"custom_is_active": 1
			},
			"*",
			order_by="from_date desc",
			as_dict=True
		)
	except:
		# Fallback without custom_is_active
		assignment = frappe.db.get_value(
			"Salary Structure Assignment",
			{
				"employee": doc.employee,
				"from_date": ("<=", actual_start_date),
				"docstatus": 1,
			},
			"*",
			order_by="from_date desc",
			as_dict=True
		)
	
	if assignment:
		doc._salary_structure_assignment = assignment
		if doc.salary_structure != assignment.salary_structure:
			doc.salary_structure = assignment.salary_structure


# =====================================================
# APPLY SUSPENSION DEDUCTION TO BASE SALARY
# =====================================================

def apply_suspension_deduction_to_base(doc, method=None):
	"""
	For suspended employees, apply the suspension deduction to the earnings/base.
	Creates a deduction entry for the suspension deduction amount.
	Handles proration when suspension starts mid-month.
	"""
	
	if not doc.employee:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	# Only work with suspended employees
	if employee.status != "Suspended":
		return
	
	# Get the salary structure assignment
	if not hasattr(doc, '_salary_structure_assignment') or not doc._salary_structure_assignment:
		return
	
	assignment = doc._salary_structure_assignment
	
	# Check if there's a suspension deduction value
	suspension_deduction_percentage = assignment.get("custom_first_suspension_deduction")
	suspension_date = employee.get("custom_first_suspension_date")
	
	if not suspension_deduction_percentage or suspension_deduction_percentage <= 0:
		return
	
	# Check if suspension falls WITHIN the salary slip period
	actual_start_date = getdate(doc.actual_start_date)
	salary_slip_start = getdate(doc.start_date)
	salary_slip_end = getdate(doc.end_date)
	
	if not suspension_date:
		return
	
	suspension_date = getdate(suspension_date)
	
	# If suspension is after the salary slip period, don't apply
	if suspension_date > salary_slip_end:
		return
	
	# Calculate which days are in suspension period within the salary slip
	suspension_start_in_period = max(suspension_date, salary_slip_start)
	suspension_end_in_period = salary_slip_end
	
	# Calculate days of suspension within salary slip period
	from frappe.utils import date_diff
	suspended_days = date_diff(suspension_end_in_period, suspension_start_in_period) + 1
	total_salary_days = getattr(doc, 'payment_days', 0) or (date_diff(salary_slip_end, salary_slip_start) + 1)
	
	if suspended_days <= 0:
		return
	
	# Calculate base for suspension deduction
	# Use the assignment's base
	base = assignment.get("base") or 0
	
	if base <= 0:
		return
	
	# Calculate deduction amount: proportional to suspended days
	# Full monthly deduction = base * suspension_percentage / 100
	# Prorated deduction = full_deduction * suspended_days / total_days
	full_deduction = (base * suspension_deduction_percentage) / 100
	prorated_deduction = (full_deduction * suspended_days) / total_salary_days
	
	# Store suspension deduction info on document for use in before_save hook
	doc._apply_suspension_deduction = {
		"percentage": suspension_deduction_percentage,
		"base": base,
		"prorated_amount": prorated_deduction,
		"suspended_days": suspended_days,
		"total_days": total_salary_days
	}


def apply_suspension_deduction_in_before_save(doc, method=None):
	"""
	Apply suspension deduction after salary components are calculated.
	This runs in before_save to modify the final deductions.
	Uses prorated amount if calculated during validate phase.
	"""
	
	if not doc.employee or not hasattr(doc, '_apply_suspension_deduction'):
		return
	
	suspension_info = doc._apply_suspension_deduction
	percentage = suspension_info.get("percentage", 0)
	base = suspension_info.get("base", 0)
	
	if percentage <= 0 or base <= 0:
		return
	
	# Use prorated amount if calculated, otherwise use full deduction
	if "prorated_amount" in suspension_info:
		deduction_amount = suspension_info.get("prorated_amount", 0)
	else:
		# Fallback: calculate full monthly deduction
		deduction_amount = (base * percentage) / 100
	
	if deduction_amount <= 0:
		return
	
	# Check if "Suspension Deduction" salary component exists, if not try to create it
	if not frappe.db.exists("Salary Component", "Suspension Deduction"):
		try:
			frappe.get_doc({
				"doctype": "Salary Component",
				"name": "Suspension Deduction",
				"salary_component_type": "Deduction",
				"is_tax_applicable": 0
			}).insert(ignore_permissions=True)
		except:
			pass  # Component might already exist or couldn't be created
	
	# Look for existing suspension deduction row
	suspension_deduction_found = False
	for row in doc.deductions:
		if row.salary_component == "Suspension Deduction":
			row.amount = deduction_amount
			suspension_deduction_found = True
			break
	
	# If not found, add new suspension deduction row
	if not suspension_deduction_found:
		doc.append("deductions", {
			"salary_component": "Suspension Deduction",
			"amount": deduction_amount,
			"depends_on_payment_days": 0,
			"do_not_include_in_total": 0
		})


def populate_suspension_info_fields(doc, method=None):
	"""
	Populate custom fields with suspension information for user visibility.
	Shows suspension date, deduction %, and current salary basis.
	"""
	if not doc.employee:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	if employee.status != "Suspended":
		# Clear suspension fields if not suspended
		doc.custom_suspension_date = None
		doc.custom_suspension_deduction_pct = None
		doc.custom_active_assignment_base = None
		doc.custom_suspension_status = "Not Suspended"
		return
	
	# Get the assignment that was used for this salary slip
	assignment = None
	if hasattr(doc, '_salary_structure_assignment') and doc._salary_structure_assignment:
		assignment = doc._salary_structure_assignment
	elif hasattr(doc, '_assignment_name'):
		assignment = frappe.db.get_value(
			"Salary Structure Assignment",
			doc._assignment_name,
			"*",
			as_dict=True
		)
	
	if not assignment:
		return
	
	# Set custom fields
	doc.custom_active_assignment_base = assignment.get('base')
	doc.custom_suspension_date = assignment.get('from_date')
	
	# Get suspension deduction percentage
	try:
		doc.custom_suspension_deduction_pct = assignment.get('custom_first_suspension_deduction', 0)
	except:
		doc.custom_suspension_deduction_pct = 0
	
	# Determine suspension status
	start_date = getdate(doc.start_date) if hasattr(doc, 'start_date') and doc.start_date else getdate(doc.actual_start_date)
	end_date = getdate(doc.end_date) if hasattr(doc, 'end_date') and doc.end_date else start_date
	assignment_from = getdate(assignment.get('from_date'))
	
	if assignment_from <= end_date:
		doc.custom_suspension_status = "In Suspension Period"
	else:
		doc.custom_suspension_status = "Before Suspension"


# =====================================================
# ENSURE HRA FORMULA IS CLEARED BEFORE SUBMIT
# =====================================================

def ensure_hra_formula_cleared_before_submit(doc, method):
	"""
	Final safeguard: Before submission, ensure HRA formula is completely cleared.
	This prevents Frappe from recalculating HRA during submission.
	"""
	
	if not doc.employee or not doc.name:
		return
	
	try:
		employee = frappe.get_doc("Employee", doc.employee)
	except:
		return
	
	if employee.status != "Suspended":
		return
	
	# Get HRA row from memory (current doc state)
	hra_in_memory = None
	for comp in doc.earnings:
		if comp.salary_component == "House Rent Allowance":
			hra_in_memory = comp
			break
	
	if not hra_in_memory:
		return
	
	# Clear formula in memory to prevent recalculation
	hra_in_memory.formula = None
	hra_in_memory.amount_based_on_formula = 0
	
	# Also clear in database to be absolutely sure
	try:
		frappe.db.sql(
			"""
			UPDATE `tabSalary Detail`
			SET formula = '', amount_based_on_formula = 0
			WHERE parent = %s AND salary_component = 'House Rent Allowance'
			""",
			(doc.name,)
		)
		frappe.db.commit()
	except Exception as e:
		frappe.log_error(f"Failed to clear HRA formula before submit: {str(e)}", "HRA Fix")


def fix_hra(doc, method):
	"""
	Fix HRA for suspended employees to use the ORIGINAL base salary, not the current suspension base.
	This runs in before_save hook, which is AFTER validate() has recalculated components.
	
	Key logic:
	1. Get the employee's FIRST (original) salary structure assignment
	2. Calculate HRA based on that original base salary
	3. Set the calculated HRA on the document
	4. Also persist to database to handle reloads and resubmissions
	"""

	if not doc.employee:
		return

	employee = frappe.get_doc("Employee", doc.employee)

	if employee.status != "Suspended":
		return

	# GET ORIGINAL BASE (FIRST EVER ASSIGNMENT)
	# Query all assignments and select the one with earliest from_date
	original_assignment = frappe.get_all(
		"Salary Structure Assignment",
		filters={
			"employee": doc.employee,
			"docstatus": 1
		},
		fields=["name", "base", "from_date"],
		order_by="from_date asc",
		limit=1
	)

	if not original_assignment:
		return

	original_base = original_assignment[0].base
	
	# Validate that original_base is actually a numeric base salary value, not a percentage
	# Base salary should typically be > 100 (at least 100+ for any real salary)
	if not original_base or original_base < 100:
		frappe.log_error(f"Invalid original_base {original_base} for employee {doc.employee}", "HRA Calculation")
		return

	# GET HRA RATE FROM STRUCTURE
	try:
		structure = frappe.get_doc("Salary Structure", doc.salary_structure)
	except:
		return

	hra_rate = 0
	for comp in structure.earnings:
		if comp.salary_component == "HRA Rate":
			hra_rate = comp.amount
			break

	if not hra_rate or hra_rate <= 0:
		return

	# CALCULATE HRA FROM ORIGINAL BASE (based on first assignment's base)
	hra_amount = flt((original_base * hra_rate) / 100, 2)

	# Find and update HRA component in memory
	hra_found = False
	for comp in doc.earnings:
		if comp.salary_component == "House Rent Allowance":
			# Check if it needs updating (might have been recalculated by Frappe)
			if flt(comp.amount, 2) != hra_amount:
				comp.amount = hra_amount
				comp.default_amount = hra_amount
			
			# CRITICAL: Always ensure formula is cleared
			comp.formula = None
			comp.amount_based_on_formula = 0
			hra_found = True
			break
	
	# If HRA component not found in memory, something is wrong - exit
	if not hra_found:
		return
	
	# Store flag on document
	doc.custom_hra_fixed_from_original_base = 1
	
	# If this is an existing document, persist the changes to database
	# This handles cases where the document is being reloaded or resubmitted
	if doc.name:
		try:
			hra_rows = frappe.db.sql(
				"""
				SELECT name, amount FROM `tabSalary Detail`
				WHERE parent = %s AND salary_component = 'House Rent Allowance'
				LIMIT 1
				""",
				(doc.name,),
				as_dict=True
			)
			
			if hra_rows:
				hra_row_name = hra_rows[0].name
				db_amount = flt(hra_rows[0].amount, 2)
				
				# Only update if the database amount doesn't match the correct amount
				if db_amount != hra_amount:
					frappe.db.set_value(
						"Salary Detail",
						hra_row_name,
						{
							"amount": hra_amount,
							"default_amount": hra_amount,
							"formula": "",  # Empty string, not None
							"amount_based_on_formula": 0
						},
						update_modified=False
					)
					frappe.db.commit()  # Force commit
		except Exception as e:
			frappe.log_error(f"Failed to persist HRA to DB: {str(e)}", "HRA Fix")
# =====================================================
# HELPER: CHECK IF LOAN IS GPF
# =====================================================

def is_gpf_loan(loan_product):
	if not loan_product:
		return False

	category = frappe.db.get_value(
		"Loan Product",
		loan_product,
		"loan_category"
	)

	return category == "GPF"


# =====================================================
# VALIDATE SALARY COMPONENTS
# =====================================================

def validate_extra_salary_components(doc, method=None):

	if not doc.custom_employee:
		return

	employee = frappe.get_doc("Employee", doc.custom_employee)

	earning_map = {d.salary_component: d for d in doc.earnings}
	deduction_map = {d.salary_component: d for d in doc.deductions}

	for row in employee.custom_employee_deduction:

		if not row.salary_component:
			continue

		is_earning = row.type == "Earning"
		target_map = earning_map if is_earning else deduction_map

		amount_to_add = row.amount or 0

		# -----------------------------
		# UPDATE EXISTING ROW
		# -----------------------------

		if row.salary_component in target_map:
			existing_row = target_map[row.salary_component]
			existing_row.amount = amount_to_add

		# -----------------------------
		# ADD NEW ROW
		# -----------------------------

		else:
			new_row = doc.append(
				"earnings" if is_earning else "deductions", {}
			)
			new_row.salary_component = row.salary_component
			new_row.amount = amount_to_add


# =====================================================
# CUSTOM OVERRIDE: SET SALARY STRUCTURE ASSIGNMENT
# =====================================================
# This function monkey-patches the SalarySlip.set_salary_structure_assignment method
# to add custom logic for suspended employees with multiple salary structure assignments

def custom_set_salary_structure_assignment(self):
	"""
	Custom override of SalarySlip.set_salary_structure_assignment for suspended employees.
	
	Handles logic:
	1. For suspended employees with multi-assignments, use the MOST RECENT assignment
	2. Ensures correct suspension structure is used, not previous full-salary structure
	3. Falls back to normal lookup for non-suspended employees
	"""
	
	# Check if already cached by suspension handler during validate phase
	if hasattr(self, '_salary_structure_assignment') and self._salary_structure_assignment:
		return  # Already cached, skip fresh lookup
	
	# Normal lookup for non-suspended employees
	self._salary_structure_assignment = frappe.db.get_value(
		"Salary Structure Assignment",
		{
			"employee": self.employee,
			"salary_structure": self.salary_structure,
			"from_date": ("<=", self.actual_start_date),
			"docstatus": 1,
		},
		"*",
		order_by="from_date desc",
		as_dict=True,
	)

	if not self._salary_structure_assignment:
		# Fallback for suspended employees with multi-assignments
		try:
			employee = frappe.get_doc("Employee", self.employee)
			if employee.status == "Suspended":
				# For suspended employees: get the MOST RECENT assignment active within the salary slip period
				# This ensures we use current suspension structure, not previous assignments
				
				all_assignments = frappe.get_all(
					"Salary Structure Assignment",
					filters={
						"employee": self.employee,
						"docstatus": 1,
					},
					fields=["name", "salary_structure", "from_date", "custom_to_date"],
					order_by="from_date asc"
				)
				
				if all_assignments:
					# Find assignments active within or overlapping salary slip period
					salary_slip_start = getdate(self.start_date) if hasattr(self, 'start_date') and self.start_date else getdate(self.actual_start_date)
					salary_slip_end = getdate(self.end_date) if hasattr(self, 'end_date') and self.end_date else salary_slip_start
					
					valid_assignments = []
					for asg in all_assignments:
						asg_from = getdate(asg.from_date)
						asg_to = getdate(asg.custom_to_date) if asg.custom_to_date else salary_slip_end
						
						# Include if assignment overlaps with salary slip period
						if asg_from <= salary_slip_end and asg_to >= salary_slip_start:
							valid_assignments.append(asg)
					
					# Use the most recent one (last in list since ordered by from_date asc)
					if valid_assignments:
						most_recent = valid_assignments[-1]
						self._salary_structure_assignment = frappe.db.get_value(
							"Salary Structure Assignment",
							most_recent.name,
							"*",
							as_dict=True
						)
						
						if self._salary_structure_assignment:
							self.salary_structure = self._salary_structure_assignment.salary_structure
							return
		except Exception as e:
			frappe.log_error(f"Error finding suspended employee assignment: {e}")
		
		# No assignment found even after fallback - throw error like core does
		from frappe import throw, bold, _
		throw(
			_(
				"Please assign a Salary Structure for Employee {0} applicable from or before {1} first"
			).format(
				bold(self.employee_name),
				bold(formatdate(self.actual_start_date)) if hasattr(self, 'formatdate') else self.actual_start_date,
			)
		)


# Monkey-patch the SalarySlip class to use our custom method
def override_salary_slip_set_salary_structure_assignment():
	"""Apply the custom set_salary_structure_assignment to the SalarySlip class"""
	try:
		from hrms.payroll.doctype.salary_slip.salary_slip import SalarySlip
		SalarySlip.set_salary_structure_assignment = custom_set_salary_structure_assignment
	except Exception as e:
		frappe.log_error(f"Failed to override SalarySlip.set_salary_structure_assignment: {str(e)}", "Custom Salary Override")


# =====================================================
# ON SUBMIT LOGIC
# =====================================================

from nit_hrms.nit_hrms.doctype.hrms_gpf_ledger.hrms_gpf_ledger import (
	ensure_opening_balance_entry
)


def on_submit(doc, method):

	ensure_opening_balance_entry(doc.employee)

	# =====================================================
	# 1) EMPLOYEE CONTRIBUTION (GPF)
	# =====================================================

	employee_contribution = sum(
		(row.amount or 0)
		for row in doc.deductions
		if row.salary_component == "General Provident Fund"
	)

	if employee_contribution > 0:

		create_gpf_entry(
			doc.employee,
			doc.posting_date,
			"Subscription",
			employee_contribution,
			"Salary Slip",
			doc.name
		)

	# =====================================================
	# 2) EMPLOYER CONTRIBUTION
	# =====================================================

	employer_contribution = sum(
		(row.amount or 0)
		for row in doc.earnings
		if row.salary_component == "GPF Employeer Contribution"
	)

	if employer_contribution > 0:

		create_gpf_entry(
			doc.employee,
			doc.posting_date,
			"Employer Contribution",
			employer_contribution,
			"Salary Slip",
			doc.name
		)

	# =====================================================
	# 3) LOAN RECOVERY (ONLY GPF LOANS)
	# =====================================================

	total_recovery = 0

	loan_names = [row.loan for row in doc.loans if row.loan]

	if loan_names:

		loans = frappe.get_all(
			"Loan",
			filters={"name": ["in", loan_names]},
			fields=["name", "loan_product"]
		)

		loan_map = {l.name: l.loan_product for l in loans}

		for row in doc.loans:

			loan_product = loan_map.get(row.loan)

			if loan_product and is_gpf_loan(loan_product):
				total_recovery += row.principal_amount or 0

	if total_recovery > 0:

		create_gpf_entry(
			doc.employee,
			doc.posting_date,
			"Advance Recovery",
			total_recovery,
			"Salary Slip",
			doc.name
		)


# =====================================================
# CREATE GPF LEDGER ENTRY
# =====================================================

def create_gpf_entry(emp, date, tx_type, amount, ref_dt, ref_name):

	if not amount or amount <= 0:
		return

	# Prevent duplicate entries
	if frappe.db.exists(
		"HRMS GPF Ledger",
		{
			"reference_doctype": ref_dt,
			"reference_name": ref_name,
			"transaction_type": tx_type
		}
	):
		return

	doc = frappe.get_doc({
		"doctype": "HRMS GPF Ledger",
		"employee_id": emp,
		"posting_date": date,
		"transaction_type": tx_type,
		"amount_currency": amount,
		"reference_doctype": ref_dt,
		"reference_name": ref_name
	})

	doc.insert(ignore_permissions=True)