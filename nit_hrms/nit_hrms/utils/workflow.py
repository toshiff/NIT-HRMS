import frappe
from frappe.utils import now
from frappe import _
from frappe.model.workflow import apply_workflow



@frappe.whitelist()
def save_approval_attachments(
    docname,
    attachment=None,
    remarks=None,
    current_status=None,
    verification_type=None,
):
    doc = frappe.get_doc("Rental Property", docname)
    doc.append(
        "approval_attachment",
        {
            "attachment": attachment,
            "remarks": remarks,
            "action_by": frappe.session.user,
            "submittedcomment_datetime": now(),
            "status": current_status,
            "verification_type": doc.workflow_state,
        },
    )
    doc.save()
    frappe.db.commit()


@frappe.whitelist()
def get_action(doctype,docname):
    from frappe.model.workflow import get_transitions

    doc = frappe.get_doc(doctype, docname)
    transitions = get_transitions(doc)
    actions = []
    for row in transitions:
        actions.append(row.get("action"))
    return actions


@frappe.whitelist()
def update_document_status(
    doctype,
    doc_name,
    action,
    attachment=None,
    remarks=None,
    current_status=None,
):

    if not remarks:
        frappe.throw("Remarks required for updation")

    doc = frappe.get_doc(doctype, doc_name)

    apply_workflow(doc, action)

    doc.reload()

    doc.append(
        "hrms_approval_workflow_track",
        {
            "attachment": attachment,
            "remarks": remarks,
            "action_by": frappe.session.user,
            "submittedcomment_datetime": now(),
            "status": doc.workflow_state,
            "verification_type": doc.workflow_state,
        },
    )

    doc.flags.ignore_validate_update_after_submit = True
    doc.flags.ignore_permissions = True

    doc.save()

    return "Success"