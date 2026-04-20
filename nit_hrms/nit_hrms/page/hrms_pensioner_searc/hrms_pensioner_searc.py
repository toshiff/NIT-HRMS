import frappe

@frappe.whitelist()
def get_pensioners(ppo_number=None, employee=None,
                   status=None, page=1, page_size=20):

    filters = {}

    if ppo_number:
        filters["ppo_number"] = ppo_number

    if employee:
        filters["employee"] = employee

    if status:
        filters["status"] = status

    start = (int(page) - 1) * int(page_size)

    pensioners = frappe.get_all(
        "HRMS Pensioner",
        filters=filters,
        fields=[
            "name",
            "ppo_number",
            "employee",
            "status",
            "current_pension",
            "da_amount",
            "additional_pension",
            "gross_pension"
        ],
        order_by="creation desc",
        start=start,
        page_length=page_size
    )

    for p in pensioners:
        emp_name = frappe.db.get_value(
            "Employee",
            p.employee,
            "employee_name"
        )
        p["employee"] = f"{p.employee} : {emp_name}" if emp_name else p.employee

    total = frappe.db.count("HRMS Pensioner", filters)

    return {
        "results": pensioners,
        "total": total
    }