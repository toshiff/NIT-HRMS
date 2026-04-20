import frappe

@frappe.whitelist()
def get_officer_list(department, grade):
    if not department or not grade:
        return []

    rec = frappe.get_all(
        "HRMS Appraisal Officer",
        filters={"department": department, "grade": grade},
        fields=["name"],
        limit=1
    )
    if not rec:
        return []

    doc = frappe.get_doc("HRMS Appraisal Officer", rec[0]["name"])

    return [d.officer for d in doc.officer_list if d.officer]

@frappe.whitelist()
def get_leave_list(department, grade):
    if not department or not grade:
        return []

    rec = frappe.get_all(
        "HRMS Appraisal Leave Details",
        filters={"department": department, "grade": grade},
        fields=["name"],
        limit=1
    )
    if not rec:
        return []

    doc = frappe.get_doc("HRMS Appraisal Leave Details", rec[0]["name"])

    return [d.list for d in doc.leave_list if d.list]

@frappe.whitelist()
def work_completion_list(department, grade):
    if not department or not grade:
        return []

    rec = frappe.get_all(
        "Work Completion Details",
        filters={"department": department, "grade": grade},
        fields=["name"],
        limit=1
    )
    if not rec:
        return []

    doc = frappe.get_doc("Work Completion Details", rec[0]["name"])

    return [d.points for d in doc.work_completion_points if d.points]

@frappe.whitelist()
def personal_attribute_list(department, grade):
    if not department or not grade:
        return []

    rec = frappe.get_all(
        "HRMS Personal Attribute Details",
        filters={"department": department, "grade": grade},
        fields=["name"],
        limit=1
    )
    if not rec:
        return []

    doc = frappe.get_doc("HRMS Personal Attribute Details", rec[0]["name"])

    return [d.items for d in doc.attribute_list if d.items]

@frappe.whitelist()
def efficiency_list(department, grade):
    if not department or not grade:
        return []

    rec = frappe.get_all(
        "HRMS Efficiency Details",
        filters={"department": department, "grade": grade},
        fields=["name"],
        limit=1
    )
    if not rec:
        return []

    doc = frappe.get_doc("HRMS Efficiency Details", rec[0]["name"])

    return [d.efficiency_items for d in doc.efficiency_items if d.efficiency_items]