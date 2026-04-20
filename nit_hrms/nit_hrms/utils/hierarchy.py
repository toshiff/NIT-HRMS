import frappe


def get_employee_designation_level(employee):
    """Return hierarchy level of employee designation"""

    designation = frappe.db.get_value("Employee", employee, "designation")

    if not designation:
        return None

    level = frappe.db.get_value("Designation", designation, "custom_hierarchy_level")

    return level


def get_logged_employee():
    """Return employee linked with logged user"""

    return frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        "name"
    )


def validate_employee_hierarchy(selected_employee, reference_employee=None):
    """
    Validate that selected employee is not lower than reference employee
    """

    if not reference_employee:
        reference_employee = get_logged_employee()

    if not reference_employee:
        return

    ref_level = get_employee_designation_level(reference_employee)
    sel_level = get_employee_designation_level(selected_employee)

    if ref_level is None or sel_level is None:
        return

    if sel_level > ref_level:
        frappe.throw(
            "You cannot select an employee with lower designation."
        )


def validate_hierarchy_fields(doc, parent_fields=None, child_tables=None):
    """
    Generic hierarchy validator

    parent_fields = ["reviewing_officer", "approving_officer"]

    child_tables = {
        "reviewing_officers": ["name1"],
        "approval_table": ["approving_officer"]
    }
    """

    # validate parent fields
    if parent_fields:
        for field in parent_fields:
            employee = doc.get(field)

            if employee:
                validate_employee_hierarchy(employee)

    # validate child tables
    if child_tables:
        for table, fields in child_tables.items():

            for row in doc.get(table) or []:

                for field in fields:

                    employee = row.get(field)

                    if employee:
                        validate_employee_hierarchy(employee)



@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_higher_designation_employees(doctype, txt, searchfield, start, page_len, filters):

    employee = filters.get("employee")

    if not employee:
        return []

    designation = frappe.db.get_value("Employee", employee, "designation")

    level = frappe.db.get_value(
        "Designation",
        designation,
        "custom_hierarchy_level"
    )

    if level is None:
        return []

    return frappe.db.sql("""
        SELECT e.name, e.employee_name
        FROM `tabEmployee` e
        JOIN `tabDesignation` d ON d.name = e.designation
        WHERE d.custom_hierarchy_level < %(level)s
        AND (e.name LIKE %(txt)s OR e.employee_name LIKE %(txt)s)
        LIMIT %(start)s, %(page_len)s
    """, {
        "level": level,
        "txt": f"%{txt}%",
        "start": start,
        "page_len": page_len
    })


