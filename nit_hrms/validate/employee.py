import frappe
from frappe.utils import getdate, add_days
from datetime import datetime
import re
from datetime import timedelta

def duplicate_salary_structure(old_name, factor):
	old_doc = frappe.get_doc("Salary Structure", old_name)

	new_doc = frappe.copy_doc(old_doc)
	new_doc.name = None
	new_doc.is_active = "Yes"

	# INDEPENDENT SUSPENSION LEVEL: Calculate based on the percentage to keep
	# The suspension_level = the percentage of salary that remains
	# 50 = keep 50% → suspension_level = 50
	# 75 = keep 75% → suspension_level = 75
	new_suspension_level = int(factor * 100)
	
	base_name = re.sub(r"-Suspension-\d+", "", old_name)

	new_doc.name = f"{base_name}-Suspension-{new_suspension_level}"
	new_doc.custom_suspension_level = str(new_suspension_level)
	
	# Set mandatory custom field with valid value
	if hasattr(old_doc, 'custom_structure_category') and old_doc.custom_structure_category:
		new_doc.custom_structure_category = old_doc.custom_structure_category
	else:
		# Default to "Salary" - valid category value
		new_doc.custom_structure_category = "Salary"

	new_doc.insert(ignore_permissions=True)
	return new_doc.name


def calculate_prorated_base(old_base, suspend_date, reduction_factor):
	suspend_date = getdate(suspend_date)

	year = suspend_date.year
	month = suspend_date.month

	if month == 12:
		last_day = 31
	else:
		last_day = (datetime(year, month + 1, 1) - datetime(year, month, 1)).days

	days_full = suspend_date.day - 1
	days_reduced = last_day - suspend_date.day + 1

	daily_full = old_base / last_day
	daily_reduced = (old_base * reduction_factor) / last_day

	return round((days_full * daily_full) + (days_reduced * daily_reduced), 2)


def create_dynamic_suspension(employee):

	emp = frappe.get_doc("Employee", employee)

	interval = int(emp.get("custom_suspension_interval") or 0)

	if interval <= 0:
		frappe.throw("Please set Suspension Interval")

	configs = [
		{
			"date": emp.get("custom_first_suspension_date"),
			"percent": emp.get("custom_first_suspension_deduction")
		},
		{
			"date": emp.get("custom_second_suspension_date"),
			"percent": emp.get("custom_second_suspension_deduction")
		},
		{
			"date": emp.get("custom_third_suspension_date"),
			"percent": emp.get("custom_third_suspension_deduction")
		}
	]

	old_assignment = frappe.db.sql("""
		SELECT name, salary_structure, base
		FROM `tabSalary Structure Assignment`
		WHERE employee = %s
		AND docstatus = 1
		ORDER BY from_date DESC
		LIMIT 1
	""", employee, as_dict=True)

	if not old_assignment:
		frappe.throw(f"No Salary Structure Assignment found for {employee}")

	old_assignment = old_assignment[0]

	current_structure = old_assignment.salary_structure
	current_base = old_assignment.base
	original_base = old_assignment.base  # Track original base separately

	applied_upto = int(emp.get("custom_suspension_applied_upto") or 0)
	for i in range(applied_upto, interval):
		config = configs[i]

		if not config["date"] or config["percent"] is None:
			# frappe.msgprint(f"Fill details for interval {i+1}")
			break

		suspend_date = getdate(config["date"])
		# INDEPENDENT REDUCTION: Each suspension applies to the ORIGINAL base
		# config["percent"] = percentage of salary to KEEP (not deduct)
		# Example: 50 = keep 50%, 75 = keep 75%
		factor = float(config["percent"]) / 100
		# Calculate reduced base from ORIGINAL
		reduced_base = original_base * factor
		
		# Create new suspended salary structure
		new_structure = duplicate_salary_structure(current_structure, factor)

		# CALCULATE PRORATED BASE FOR SUSPENSION MONTH
		suspend_date_day = suspend_date.day
		year = suspend_date.year
		month = suspend_date.month

		if month == 12:
			last_day = 31
			next_month_start = datetime(year + 1, 1, 1).date()
		else:
			last_day = (datetime(year, month + 1, 1) - datetime(year, month, 1)).days
			next_month_start = datetime(year, month + 1, 1).date()

		# Days full (before suspension) + Days reduced (after suspension)
		days_full = suspend_date_day - 1
		days_reduced = last_day - suspend_date_day + 1

		daily_full = current_base / last_day
		daily_reduced = reduced_base / last_day

		prorated_base = round((days_full * daily_full) + (days_reduced * daily_reduced), 2)
		end_of_month = datetime(year, month, last_day).date()
		
		# CLOSE PREVIOUS ASSIGNMENT PROPERLY (update old one's end date)
		frappe.db.sql("""
			UPDATE `tabSalary Structure Assignment`
			SET custom_to_date = %s
			WHERE employee = %s
			AND docstatus = 1
			AND from_date < %s
			AND (custom_to_date IS NULL OR custom_to_date >= %s)
		""", (add_days(suspend_date, -1), employee, suspend_date, suspend_date))

		# CREATE PRORATED ASSIGNMENT FOR SUSPENSION MONTH
		frappe.get_doc({
			"doctype": "Salary Structure Assignment",
			"employee": employee,
			"salary_structure": new_structure,
			"from_date": suspend_date,
			"custom_to_date": end_of_month,
			"base": round(prorated_base)
		}).insert(ignore_permissions=True)

		# CREATE FULL REDUCED ASSIGNMENT FROM NEXT MONTH
		frappe.get_doc({
			"doctype": "Salary Structure Assignment",
			"employee": employee,
			"salary_structure": new_structure,
			"from_date": next_month_start,
			"base": round(reduced_base)
		}).insert(ignore_permissions=True)

		# UPDATE TRACKER
		frappe.db.set_value(
			"Employee",
			employee,
			"custom_suspension_applied_upto",
			i + 1
		)

		# UPDATE FOR NEXT ITERATION: Use reduced_base as current for next suspension
		current_structure = new_structure
		current_base = reduced_base																																																																																																																																																																																																																																																																																																									


@frappe.whitelist()
def apply_dynamic_suspension(employee):
	create_dynamic_suspension(employee)
def create_employee_based_permissions(doc, method=None):

	users_to_allow = set()

	if doc.user_id and frappe.db.exists("User", doc.user_id):
		users_to_allow.add(doc.user_id)

	for row in doc.custom_leave_approval:
		if row.approver and frappe.db.exists("User", row.approver):
			users_to_allow.add(row.approver)

	for user in users_to_allow:
		if not frappe.db.exists("User Permission", {
			"user": user,
			"allow": "Employee",
			"for_value": doc.name
		}):
			frappe.get_doc({
				"doctype": "User Permission",
				"user": user,
				"allow": "Employee",
				"for_value": doc.name,
				"apply_to_all_doctypes": 1
			}).insert(ignore_permissions=True)



# =====================================================
# RULE UPDATED → APPLY TO ALL MATCHING EMPLOYEES
# =====================================================
def apply_leave_rule_to_employees(doc, method=None):

	if not (doc.department and doc.designation and doc.employee_grade):
		return

	employees = frappe.get_all(
		"Employee",
		filters={
			"department": doc.department,
			"designation": doc.designation,
			"grade": doc.employee_grade
		},
		fields=["name"]
	)

	for emp in employees:
		emp_doc = frappe.get_doc("Employee", emp.name)

		cleaned_rows = [
			row for row in emp_doc.custom_leave_approval
			if row.approver and frappe.db.exists("User", row.approver)
		]
		emp_doc.set("custom_leave_approval", cleaned_rows)

		approver_user = None

		if doc.approver_type == "Reporting Manager":
			manager = frappe.db.get_value("Employee", emp.name, "reports_to")
			if manager:
				approver_user = frappe.db.get_value("Employee", manager, "user_id")

		elif doc.approver_type == "Role":
			if doc.approver_user and frappe.db.exists("User", doc.approver_user):
				approver_user = doc.approver_user
			elif doc.approver_role:
				users = frappe.get_all("Has Role",
					filters={"role": doc.approver_role},
					fields=["parent"]
				)
				for u in users:
					if frappe.db.get_value("User", u.parent, "enabled"):
						approver_user = u.parent
						break

		if not approver_user:
			continue

		existing_row = next(
			(row for row in emp_doc.custom_leave_approval if row.approval_level == doc.approval_level),
			None
		)

		if existing_row:
			existing_row.approver = approver_user
			existing_row.approver_role = doc.approver_role
		else:
			emp_doc.append("custom_leave_approval", {
				"approval_level": doc.approval_level,
				"approver": approver_user,
				"approver_role": doc.approver_role
			})

		emp_doc.save(ignore_permissions=True)
		create_employee_based_permissions(emp_doc)



def get_employee_permission_query_conditions(user):
	if "System Manager" in frappe.get_roles(user):
		return ""
	return f"`tabEmployee`.user_id = '{user}'"



# =====================================================
# EMPLOYEE CREATED/UPDATED → SYNC ALL RULES
# =====================================================
def sync_employee_leave_approvers(doc, method=None):

	if getattr(doc, "_syncing_leave_rules", False):
		return

	if not (doc.department and doc.designation and doc.grade):
		return

	doc._syncing_leave_rules = True

	rules = frappe.get_all(
		"Leave Approval Rule",
		filters={
			"department": doc.department,
			"designation": doc.designation,
			"employee_grade": doc.grade,
			"enabled": 1
		},
		fields=[
			"approval_level",
			"approver_type",
			"approver_role",
			"approver_user"
		],
		order_by="approval_level asc"
	)

	updated = False
	rule_levels = set()

	for rule in rules:
		rule_levels.add(rule.approval_level)
		approver_user = None

		if rule.approver_type == "Reporting Manager":
			manager = frappe.db.get_value("Employee", doc.name, "reports_to")
			if manager:
				approver_user = frappe.db.get_value("Employee", manager, "user_id")

		elif rule.approver_type == "Role":
			if rule.approver_user and frappe.db.exists("User", rule.approver_user):
				approver_user = rule.approver_user
			elif rule.approver_role:
				users = frappe.get_all("Has Role",
					filters={"role": rule.approver_role},
					fields=["parent"]
				)
				for u in users:
					if frappe.db.get_value("User", u.parent, "enabled"):
						approver_user = u.parent
						break

		if not approver_user:
			continue

		existing_row = next(
			(row for row in doc.custom_leave_approval if row.approval_level == rule.approval_level),
			None
		)

		if existing_row:
			if existing_row.approver != approver_user:
				existing_row.approver = approver_user
				existing_row.approver_role = rule.approver_role
				updated = True
		else:
			doc.append("custom_leave_approval", {
				"approval_level": rule.approval_level,
				"approver": approver_user,
				"approver_role": rule.approver_role
			})
			updated = True

	doc.set("custom_leave_approval", [
		row for row in doc.custom_leave_approval if row.approval_level in rule_levels
	])

	if updated:
		doc.save(ignore_permissions=True)

	create_employee_based_permissions(doc)
	doc._syncing_leave_rules = False



def calculate_salary_component_amount(doc, method=None):
	if not doc.custom_employee_deduction:
		return

	salary_structure = frappe.get_all(
		"Salary Structure",
		filters={"custom_employee": doc.name, "is_active": "Yes"},
		fields=["name"],
		order_by="modified desc",
		limit=1
	)

	if not salary_structure:
		return

	ss_doc = frappe.get_doc("Salary Structure", salary_structure[0].name)

	basic = 0
	da_rate = 0

	for row in ss_doc.earnings:
		if row.salary_component == "Basic Pay":
			basic = row.amount or 0
		elif row.salary_component == "DA Rate":
			da_rate = row.amount or 0

	da_amount = basic * (da_rate / 100)
	base_total = basic + da_amount

	if base_total == 0:
		return

	for row in doc.custom_employee_deduction:
		if not row.salary_component:
			continue

		calc_type = row.get("calculation_type")

		# FIXED MODE
		if calc_type == "Fixed":
			row.amount = row.get("component_amount") or 0
			continue

		# PERCENT MODE
		if calc_type == "Percent" and row.get("component_percent"):
			raw_amount = base_total * (row.component_percent / 100)

			if row.salary_component == "General Provident Fund":
				row.amount = math.ceil(raw_amount / 1000) * 1000

			elif row.salary_component in ("DCPS", "NPS"):
				row.amount = round(raw_amount)

			else:
				row.amount = round(raw_amount)

def suspension_flag(doc, method=None):
	if doc.status == "Suspended":
		doc.custom_ever_suspended = 1
	else:
		doc.custom_ever_suspended = 0

def update_salary_structure(doc, method=None):
	if not doc.custom_employee_deduction:
		return

	salary_structures = frappe.get_all(
		"Salary Structure",
		filters={"custom_employee": doc.name, "docstatus": ["!=", 2]},
		fields=["name"]
	)

	if not salary_structures:
		return

	for ss in salary_structures:
		ss_doc = frappe.get_doc("Salary Structure", ss.name)

		earning_map = {d.salary_component: d for d in ss_doc.earnings}
		deduction_map = {d.salary_component: d for d in ss_doc.deductions}

		for row in doc.custom_employee_deduction:
			if not row.salary_component:
				continue

			is_earning = row.type == "Earning"
			target_map = earning_map if is_earning else deduction_map

			raw_amount = row.amount or 0

			if row.salary_component == "General Provident Fund":
				amount = math.ceil(raw_amount / 1000) * 1000
			elif row.salary_component in ("DCPS", "NPS"):
				amount = round(raw_amount)
			else:
				amount = raw_amount

			# UPDATE
			if row.salary_component in target_map:
				target_map[row.salary_component].amount = amount
			else:
				new_row = ss_doc.append(
					"earnings" if is_earning else "deductions", {}
				)
				new_row.salary_component = row.salary_component
				new_row.amount = amount

		# Recalculate totals
		ss_doc.total_earning = sum(d.amount or 0 for d in ss_doc.earnings)
		ss_doc.total_deduction = sum(d.amount or 0 for d in ss_doc.deductions)
		ss_doc.net_pay = ss_doc.total_earning - ss_doc.total_deduction

		ss_doc.save(ignore_permissions=True)

def handle_employee_suspension_status_change(doc, method=None):

	if not doc.has_value_changed("status"):
		return

	old_status = doc.get_doc_before_save().status if doc.get_doc_before_save() else None
	new_status = doc.status

	if old_status != "Suspended" or new_status != "Active":
		return

	employee = doc.name

	# REVOCATION DATE
	revocation_date = doc.get("custom_suspension_revoked_date")
	revocation_date = getdate(revocation_date) if revocation_date else getdate()

	# GET STRUCTURES
	all_structures = frappe.get_all(
		"Salary Structure",
		filters={"custom_employee": employee},
		fields=["name", "custom_suspension_level"]
	)

	original_structure_name = None
	suspension_structure_names = []

	for ss in all_structures:
		if not ss.custom_suspension_level and "Suspension" not in ss.name:
			original_structure_name = ss.name
		else:
			suspension_structure_names.append(ss.name)
	# STEP 1: get current first
	current = frappe.db.sql("""
		SELECT name, salary_structure, from_date
		FROM `tabSalary Structure Assignment`
		WHERE employee = %s
		AND (custom_to_date IS NULL OR custom_to_date >= %s)
		AND from_date <= %s
		ORDER BY from_date DESC
		LIMIT 1
	""", (employee, revocation_date, revocation_date), as_dict=True)

	# STEP 2: check existence
	if not current:
		return

	current = current[0]
	# IMPORTANT FIX: GET ORIGINAL BASE FROM ORIGINAL STRUCTURE ONLY
	original_base_data = frappe.db.sql("""
		SELECT base
		FROM `tabSalary Structure Assignment`
		WHERE employee = %s
		AND docstatus = 1
		AND (salary_structure NOT LIKE '%%Suspension%%')
		AND from_date < %s
		ORDER BY from_date DESC
		LIMIT 1
	""", (employee, current.from_date), as_dict=True)

	if not original_base_data:
		return

	original_base = original_base_data[0].base

	


	# 🔹 GET SUSPENSION %
	suspension_doc = frappe.get_doc("Salary Structure", current.salary_structure)
	suspension_level = float(suspension_doc.custom_suspension_level or 100)

	suspension_base = original_base * (suspension_level / 100)

	# MONTH CALC
	year = revocation_date.year
	month = revocation_date.month

	if month == 12:
		last_day = 31
	else:
		last_day = (datetime(year, month + 1, 1) - datetime(year, month, 1)).days

	end_of_month = datetime(year, month, last_day).date()

	days_suspended = revocation_date.day - 1
	days_original = last_day - revocation_date.day + 1

	daily_suspended = suspension_base / last_day
	daily_original = original_base / last_day

	prorated_base = round(
		(days_suspended * daily_suspended) +
		(days_original * daily_original), 2
	)

	# CLOSE OLD ASSIGNMENT
	frappe.db.set_value(
		"Salary Structure Assignment",
		current.name,
		"custom_to_date",
		add_days(revocation_date, -1)
	)

	# CREATE PRORATED (REVOCATION MONTH)
	existing = frappe.db.exists("Salary Structure Assignment", {
		"employee": employee,
		"from_date": revocation_date
	})

	if not existing:
		frappe.get_doc({
			"doctype": "Salary Structure Assignment",
			"employee": employee,
			"salary_structure": original_structure_name,
			"from_date": revocation_date,
			"custom_to_date": end_of_month,
			"base": round(prorated_base)
		}).insert(ignore_permissions=True)

	# NEXT MONTH START
	if revocation_date.month == 12:
		next_month_start = datetime(revocation_date.year + 1, 1, 1).date()
	else:
		next_month_start = datetime(revocation_date.year, revocation_date.month + 1, 1).date()

	# FULL SALARY (NEXT MONTH)
	frappe.get_doc({
		"doctype": "Salary Structure Assignment",
		"employee": employee,
		"salary_structure": original_structure_name,
		"from_date": next_month_start,
		"base": original_base
	}).insert(ignore_permissions=True)

	# DEACTIVATE SUSPENSION STRUCTURES
	for ss in suspension_structure_names:
		frappe.db.set_value("Salary Structure", ss, "is_active", "No")

	# ACTIVATE ORIGINAL
	if original_structure_name:
		frappe.db.set_value("Salary Structure", original_structure_name, "is_active", "Yes")