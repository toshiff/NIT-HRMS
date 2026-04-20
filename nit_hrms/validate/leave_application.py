from frappe.model.workflow import apply_workflow
from frappe.utils import now
import frappe


# =====================================================
# BUILD APPROVAL FLOW ON SUBMIT
# =====================================================
def build_leave_custom_approval_flow(doc, method):

    if doc.custom_approval_flow:
        return

    employee = frappe.get_doc("Employee", doc.employee)

    rules = frappe.get_all(
        "Leave Approval Rule",
        filters={
            "department": employee.department,
            "employee_grade": employee.grade,
            "designation": employee.designation,
            "enabled": 1
        },
        order_by="approval_level asc",
        fields=[
            "approval_level",
            "approver_type",
            "approver_role",
            "approver_user"
        ]
    )

    if not rules:
        frappe.throw("No Leave Approval Rules defined for this employee")

    for rule in rules:
        approver = None

        if rule.approver_type == "Reporting Manager":
            manager = frappe.db.get_value("Employee", employee.name, "reports_to")
            if manager:
                approver = frappe.db.get_value("Employee", manager, "user_id")

        elif rule.approver_type == "Role":

            if rule.approver_user and frappe.db.exists("User", rule.approver_user):
                approver = rule.approver_user

            elif rule.approver_role:
                users = frappe.get_all(
                    "Has Role",
                    filters={"role": rule.approver_role},
                    fields=["parent"]
                )
                for u in users:
                    if frappe.db.get_value("User", u.parent, "enabled"):
                        approver = u.parent
                        break

        if not approver:
            frappe.throw(f"Approver missing at level {rule.approval_level}")

        doc.append("custom_approval_flow", {
            "approval_level": rule.approval_level,
            "approver": approver,
            "status": "Pending"
        })

    doc.custom_current_approval_level = rules[0].approval_level
    doc.custom_approval_status = "Pending"



@frappe.whitelist()
def approve_leave(leave_name, remarks=None):
    leave = frappe.get_doc("Leave Application", leave_name)
    user = frappe.session.user

    applicant_user = frappe.db.get_value("Employee", leave.employee, "user_id")

    for row in leave.custom_approval_flow:
        if row.approval_level == leave.custom_current_approval_level:

            if row.approver != user:
                frappe.throw("You are not authorized to approve this leave")

            if user == applicant_user:
                frappe.throw("You cannot approve your own leave")

            row.db_set("status", "Approved")
            row.db_set("action_date", now())
            row.db_set("remarks", remarks)

            next_level = get_next_level(leave)

            if next_level:
                leave.db_set("custom_current_approval_level", next_level)
                return

            leave.reload()
            leave = apply_workflow(leave, "Approve")
            leave.save(ignore_permissions=True)
            leave.db_set("custom_approval_status", "Approved")
            return

    frappe.throw("Approval level mismatch")


# =====================================================
# REJECT LEAVE
# =====================================================
@frappe.whitelist()
def reject_leave(leave_name, remarks):
    leave = frappe.get_doc("Leave Application", leave_name)
    user = frappe.session.user

    applicant_user = frappe.db.get_value("Employee", leave.employee, "user_id")

    for row in leave.custom_approval_flow:
        if row.approval_level == leave.custom_current_approval_level:

            if row.approver != user:
                frappe.throw("You are not authorized to reject this leave")

            if user == applicant_user:
                frappe.throw("You cannot reject your own leave")

            row.db_set("status", "Rejected")
            row.db_set("action_date", now())
            row.db_set("remarks", remarks)

            leave.reload()
            leave = apply_workflow(leave, "Reject")
            leave.save(ignore_permissions=True)
            leave.db_set("custom_approval_status", "Rejected")
            return

    frappe.throw("Approval level mismatch")


# =====================================================
# GET NEXT LEVEL
# =====================================================
def get_next_level(leave):
    levels = sorted([r.approval_level for r in leave.custom_approval_flow])
    for lvl in levels:
        if lvl > leave.custom_current_approval_level:
            return lvl
    return None

# =====================================================
# GET CURRENT APPROVER (FOR JS)
# =====================================================
@frappe.whitelist()
def get_current_approver(leave_name):
    leave = frappe.get_doc("Leave Application", leave_name)

    for row in leave.custom_approval_flow:
        if row.approval_level == leave.custom_current_approval_level:
            return row.approver

    return None


def validate_leave_approval_security(doc, method=None):

    if not doc.custom_approval_flow:
        return

    current_user = frappe.session.user
    applicant_user = frappe.db.get_value("Employee", doc.employee, "user_id")

    action = frappe.form_dict.get("workflow_action") or doc.workflow_state

    if action == "Submit":
        return

    if action in ("Approve", "Reject") and current_user == applicant_user:
        frappe.throw("You cannot approve or reject your own leave application.")

    current_row = next(
        (r for r in doc.custom_approval_flow if r.approval_level == doc.custom_current_approval_level),
        None
    )

    if action in ("Approve", "Reject") and current_row:
        if current_user != current_row.approver:
            frappe.throw("You are not the assigned approver for this approval level.")


