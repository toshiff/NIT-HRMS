frappe.ui.form.on("Leave Application", {
    refresh(frm) {

        if (!frm.doc.name || frm.doc.__islocal) return;

        setTimeout(() => {
            if (frm.doc.workflow_state === "Pending Approval") {
                frm.page.clear_actions();
                frm.page.clear_menu();

                frm.page.wrapper.find('.actions-btn-group').hide();
            }
        }, 300);

        if (frm.doc.custom_approval_status !== "Pending") return;

        const current_user = frappe.session.user;

        frappe.db.get_value("Employee", { name: frm.doc.employee }, "user_id")
            .then(r => {

                const applicant_user = r.message.user_id;

                if (current_user === applicant_user) return;

                let current_row = (frm.doc.custom_approval_flow || []).find(row =>
                    row.approval_level === frm.doc.custom_current_approval_level
                );

                if (!current_row || current_row.approver !== current_user) return;

                frm.add_custom_button("Approve", () => {
                    frappe.call({
                        method: "nit_hrms.validate.leave_application.approve_leave",
                        args: { leave_name: frm.doc.name },
                        freeze: true,
                        freeze_message: "Approving...",
                        callback: () => frm.reload_doc()
                    });
                }).addClass("btn-success");

                frm.add_custom_button("Reject", () => {
                    frappe.prompt(
                        [{ label: "Remarks", fieldname: "remarks", fieldtype: "Small Text", reqd: 1 }],
                        (data) => {
                            frappe.call({
                                method: "nit_hrms.validate.leave_application.reject_leave",
                                args: {
                                    leave_name: frm.doc.name,
                                    remarks: data.remarks
                                },
                                freeze: true,
                                freeze_message: "Rejecting...",
                                callback: () => frm.reload_doc()
                            });
                        }
                    );
                }).addClass("btn-danger");

            });
    }
});
