import frappe
from frappe.utils import getdate

def validate_salary_structure_assignment(doc, method=None):
    """
    Ensure Salary Structure Assignment exists for payroll start date.
    For suspended employees, allow assignments that overlap with payroll period.
    """

    if not doc.employees:
        return

    for emp in doc.employees:
        employee_id = emp.employee

        try:
            employee = frappe.get_doc("Employee", employee_id)
        except:
            continue

        # Get latest valid assignment BEFORE payroll start
        assignment = frappe.db.sql("""
            SELECT name, from_date
            FROM `tabSalary Structure Assignment`
            WHERE employee = %s
            AND docstatus = 1
            AND from_date <= %s
            ORDER BY from_date DESC
            LIMIT 1
        """, (employee_id, doc.start_date), as_dict=True)

        if assignment:
            continue  # valid record exists → no issue

        # For suspended employees, check if any assignment overlaps with payroll period
        if employee.status == "Suspended":
            overlapping_assignment = frappe.db.sql("""
                SELECT name, from_date
                FROM `tabSalary Structure Assignment`
                WHERE employee = %s
                AND docstatus = 1
                AND (
                    (from_date <= %s AND (custom_to_date IS NULL OR custom_to_date >= %s))
                    OR from_date <= %s
                )
                ORDER BY from_date ASC
                LIMIT 1
            """, (employee_id, doc.end_date, doc.start_date, doc.end_date), as_dict=True)

            if overlapping_assignment:
                continue  # suspended employee has overlapping assignment

        # No valid assignment → get nearest future record for error context
        future_assignment = frappe.db.sql("""
            SELECT name, from_date, salary_structure
            FROM `tabSalary Structure Assignment`
            WHERE employee = %s
            AND docstatus = 1
            ORDER BY from_date ASC
            LIMIT 1
        """, (employee_id,), as_dict=True)

        if not future_assignment:
            frappe.throw(f"No Salary Structure Assignment found for Employee {employee_id}")

        future_assignment = future_assignment[0]


# @frappe.whitelist()
# def get_filtered_employees(payroll_entry, payroll_type,
#                            branch=None, department=None,
#                            designation=None, grade=None):

#     filters = {}


#     if payroll_type == "Suspended":
#         filters["status"] = "Suspended"
#     else:
#         filters["status"] = "Active"

#     if payroll_type == "Pension":
#         filters["custom_is_pensioner"] = 1
#     else:
#         filters["custom_is_pensioner"] = 0

#     if branch:
#         filters["branch"] = branch

#     if department:
#         filters["department"] = department

#     if designation:
#         filters["designation"] = designation

#     if grade:
#         filters["grade"] = grade

#     employees = frappe.get_all(
#         "Employee",
#         filters=filters,
#         fields=[
#             "name",
#             "employee_name",
#             "department",
#             "designation"
#         ]
#     )

#     return employees

@frappe.whitelist()
def get_filtered_employees(payroll_entry, payroll_type,
                          branch=None, department=None,
                          designation=None, grade=None):

    filters = {}

    # Status logic (independent)
    if payroll_type == "Suspended":
        filters["status"] = "Suspended"
    elif payroll_type == "Active":
        filters["status"] = "Active"

    # Pension logic (independent)
    if payroll_type == "Pension":
        filters["custom_is_pensioner"] = 1

    if branch:
        filters["branch"] = branch

    if department:
        filters["department"] = department

    if designation:
        filters["designation"] = designation

    if grade:
        filters["grade"] = grade

    employees = frappe.get_all(
        "Employee",
        filters=filters,
        fields=[
            "name",
            "employee_name",
            "department",
            "designation"
        ]
    )

    return employees