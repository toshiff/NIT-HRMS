// Copyright (c) 2026, VIPL and contributors
// For license information, please see license.txt
frappe.ui.form.on("NIT Employee Promotion", {
    refresh(frm){
        frm.fields_dict.get_details.$input.addClass('btn-primary');
        frm.fields_dict.move.$input.addClass('btn-primary');
        frm.fields_dict.active_emp_excel.$input.addClass("btn-primary");
        frm.fields_dict.shortlisted_emp_excel.$input.addClass("btn-primary");
        frm.fields_dict.action_button.$input.addClass("btn-primary");
        // frm.fields_dict.move.$input.prop("disabled", true);
        frm.disable_save();
        breadcrumb_setting(frm);
        frm.page.clear_indicator();
        $(".actions-btn-group").hide();
        frm.trigger("hide_n_show_child_table_fields");
    },
    hide_n_show_child_table_fields(frm){
        var df = frappe.meta.get_docfield("Promotion Candidate CT","authority_decision", frm.doc.name);
        df.read_only = 1
        // var df = frappe.meta.get_docfield("Promotion Candidate CT","authority_decision", frm.doc.name);
        // df.hidden = 1
        var df1 = frappe.meta.get_docfield("Promotion Candidate CT","committee_decision", frm.doc.name);
        df1.read_only = 1
    },
    action_button(frm){
        show_preview(frm);
    },
    before_load: function(frm) {
        frm.trigger("hide_n_show_child_table_fields");
    },
    get_details: function(frm) {
        // frm.fields_dict.move.$input.prop("disabled", true);

        frm.clear_table("active_employee_details");
        frm.refresh_field("active_employee_details");

        frappe.call({
            method: "nit_hrms.nit_hrms.doctype.nit_employee_promotion.nit_employee_promotion.get_active_employees",
            args: {
                department: frm.doc.department,
                designation: frm.doc.designation,
                grade: frm.doc.grade,
                pay_scale: frm.doc.pay_scale,
            },
            callback: function(r) {

                if (r.message && r.message.length > 0) {

                    r.message.forEach(emp => {
                        let row = frm.add_child("active_employee_details");

                        row.employee = emp.employee;
                        row.employee_name = emp.employee_name;
                        row.department = emp.department;
                        row.designation = emp.designation;
                        row.grade = emp.grade;
                        row.date_of_joining = emp.date_of_joining;
                        row.service_year = emp.service_year;
                        row.employee_number = emp.employee_number;
                        row.division = emp.custom_division;
                        row.gender = emp.gender;
                        row.date_of_retirement = emp.date_of_retirement;
                    });

                    frm.refresh_field("active_employee_details");

                    // frm.fields_dict.move.$input.prop("disabled", false);

                } else {

                    frappe.msgprint(__("No Active Employees found for selected filters."));

                    // frm.fields_dict.move.$input.prop("disabled", true);
                }
            }
        });
    },
    active_emp_excel(frm){
        const rows = frm.doc.active_employee_details || [];

        if (!rows.length) {
            frappe.msgprint(__("No Active Employee Details to export."));
            return;
        }

        open_url_post(
            "/api/method/nit_hrms.nit_hrms.doctype.nit_employee_promotion.nit_employee_promotion.download_active_employee_details_excel",
            {
                rows_json: JSON.stringify(rows)
            }
        );
    },
    
    shortlisted_emp_excel(frm){
        const rows = frm.doc.shortlisted_employees || [];

        if (!rows.length) {
            frappe.msgprint(__("No Shortlisted Employee Details to export."));
            return;
        }

        open_url_post(
            "/api/method/nit_hrms.nit_hrms.doctype.nit_employee_promotion.nit_employee_promotion.download_shortlisted_employee_details_excel",
            {
                rows_json: JSON.stringify(rows)
            }
        );
    },
move(frm) {
    if (!frm.doc.active_employee_details || frm.doc.active_employee_details.length === 0) {
        frappe.msgprint({
            title: __("Action Required"),
            indicator: "orange",
            message: __("Please click <b>Get Details</b> first to load employees.")
        });
        return;
    }

    let selected_rows = frm.fields_dict.active_employee_details.grid.get_selected_children();

    if (!selected_rows || selected_rows.length === 0) {
        frappe.msgprint(__("Please select at least one employee from Active Employee Details."));
        return;
    }

    let existing = new Set((frm.doc.shortlisted_employees || []).map(r => r.employee));

    selected_rows.forEach(row => {

        if (!existing.has(row.employee)) {
            let new_row = frm.add_child("shortlisted_employees");

            new_row.employee = row.employee;
            new_row.employee_name = row.employee_name;
            new_row.department = row.department;
            new_row.designation = row.designation;
            new_row.grade = row.grade;

            existing.add(row.employee);
        }

        frm.get_field("active_employee_details")
            .grid.grid_rows_by_docname[row.name]
            .remove();
    });

    frm.refresh_field("active_employee_details");
    frm.refresh_field("shortlisted_employees");

    frappe.msgprint(__("Selected employee(s) moved successfully."));
}
    

});
function show_preview(frm) {
    const project_general_details = generateGeneralDetails(frm);

    const preview_details_html = $(`
        <div style="font-size: 12px;">
            ${project_general_details}
        </div>`);

    const dialog = new frappe.ui.Dialog({
        title: "Employee Promotion",
        fields: [
            { fieldname: "preview_html", fieldtype: "HTML", options: preview_details_html },
            { fieldname: "workflow_action_buttons", fieldtype: "HTML" },
        ],
        size: "extra-large",
    });

    generate_workflow_action_buttons(frm, dialog);
    dialog.show();
    setTimeout(() => {
        dialog.$wrapper.find(".preview-remarks-input").on("input", function () {
            const value = $(this).val();
            frm.set_value("remarks_by_approvers", value);
        });
    }, 300);

}

// GENERATE INPUT ROWS
function generateInputRows(fields) {
    const rowSize = 4;
    let rows = "";

    for (let i = 0; i < fields.length; i += rowSize) {
        rows += '<div class="row">';

        for (let j = 0; j < rowSize; j++) {
            if (i + j < fields.length) {
                const field = fields[i + j];

                rows += `<div class="col-md-3">`;

                rows += `
                    <label>
                        ${field.label}
                        ${field.required ? '<span style="color:red">*</span>' : ""}
                    </label>
                `;

                if (field.type === "checkbox") {
                    rows += `
                        <div style="padding-top: 6px;">
                            <input type="checkbox" ${field.value ? "checked" : ""} disabled>
                        </div>
                    `;
                } else if (field.type === "textarea") {
                    rows += `
                        <textarea class="form-control"
                                style="background-color:#f3f3f3; height:80px;"
                                readonly>${field.value || ""}</textarea>
                    `;
                } else {
                    rows += `
                        <input style="background-color:#f3f3f3;" 
                            type="text" 
                            class="form-control"
                            value="${field.value || ""}" 
                            readonly>
                    `;
                }

                rows += `</div>`;
            }
        }

        rows += `</div><br>`;
    }
    return rows;
}

// GENERAL DETAILS
function generateGeneralDetails(frm) {
    const detailsFields = [
        { label: "Organization", value: frm.doc.company},
        { label: "Promotion Cycle Name", value: frm.doc.promotion_cycle_name},
        { label: "Promotion Cycle Year", value: frm.doc.promotion_cycle_year},
        { label: "Effective Date", value: frm.doc.effective_date}        
    ];
    return `
        ${generateInputRows(detailsFields)}
        ${generateRemarksSection(frm)}
        ${generateAttachmentTable(frm)}
        <hr>
    `;
}
// else if (frm.doc.approved_by_ae_ii == 1 && frm.doc.approved_by_ae_i == 1 && frm.doc.approved_by_ee == 1 && frm.doc.approved_by_se == 1){
//         return "";
//     } 
function generateRemarksSection(frm) {
    if (frm.is_new()) {
        return `
            <h4 style="margin-top:20px;">Remarks</h4>
            <div class="row">
                <div class="col-md-12">
                    <textarea class="form-control"
                        style="background-color:#f3f3f3; height:120px;"
                        readonly>${frm.doc.remarks || ""}</textarea>
                </div>
            </div>
            <hr>
        `;
    } 
    else if (frm.doc.workflow_state != "Saved") {
        return `
            <h4 style="margin-top:20px;"><b>Approver Remarks<span style="color:red">*</span></b></h4>
            <div class="row">
                <div class="col-md-12">
                    <textarea 
                        class="form-control preview-remarks-input"
                        data-fieldname="remarks_by_approvers"
                        style="background-color:#fff; height:120px;">${frm.doc.remarks_by_approvers || ""}</textarea>
                </div>
            </div>
            <hr>
        `;
    }
    else{
        return "";
    }
}

function generateAttachmentTable(frm) {
    if ((!frm.is_new() && (frm.doc.workflow_state != "Submitted") && frm.doc.workflow_state != "Saved" )){
        const attachments = frm.doc.hrms_approval_workflow_track || [];

        let html = `
            <h4 style="margin-top:20px;"><b>Approval Attachments</b></h4>
        `;

        if (!attachments.length) {
            html += `<p style="color:#888;">No attachments added.</p><hr>`;
            return html;
        }

        html += `
            <table class="table table-bordered" style="font-size:12px;">
                <thead>
                    <tr>
                        <th style="width:30%">Action By</th>
                        <th style="width:40%">Remarks</th>
                        <th style="width:20%">Submission Date and Time</th>
                        <th style="width:30%">Status</th>
                    </tr>
                </thead>
                <tbody>
        `;
        attachments.forEach(row => {
            html += `
                <tr>
                    <td>${row.action_by || ""}</td>
                    <td>${row.remarks || ""}</td>
                    <td>${frappe.format(row.submittedcomment_datetime,  { fieldtype: 'Datetime' }) || ""}</td>
                    <td>${row.verification_type || ""}</td>
                </tr>
            `;
        });

        html += `
                </tbody>
            </table>
            <hr>
        `;

        return html;
    }
    else{
        return "";
    }
    
}

// WORKFLOW ACTION BUTTONS
function generate_workflow_action_buttons(frm, dialog) {
    if (!frm.is_new()) {
        frappe.call({
            method: "nit_hrms.nit_hrms.utils.workflow.get_action",
            args: {
                doctype: frm.doc.doctype,
                docname: frm.doc.name,
            },
            callback: function (response) {
                if (response?.message?.length > 0) {
                    if (frm.is_dirty()) {

                        dialog.fields_dict.workflow_action_buttons.$wrapper.html(`
                            <div class="container">
                                <div class="row">
                                    <div class="col-md-12 d-flex justify-content-end">
                                        <button class="btn btn-primary save-doc-btn">
                                            Save
                                        </button>
                                    </div>
                                </div>
                            </div>
                        `);

                        dialog.$wrapper.on("click", ".save-doc-btn", async function () {
                            await frm.save();
                            dialog.hide();
                        });

                        return;
                    }
                    else{
                        let buttons = response.message
                            .map(
                                (action) =>
                                    `<button type="button" class="workflow-action-button btn btn-primary btn-md mr-2" data-action="${action}">
                                        ${__(action)}
                                    </button>`
                            )
                            .join("");

                        dialog.fields_dict.workflow_action_buttons.$wrapper.html(`
                            <div class="container">
                                <div class="row">
                                    <div class="col-md-12 d-flex justify-content-end">
                                        ${buttons}
                                    </div>
                                </div>
                            </div>
                        `);

                        dialog.$wrapper.on("click", ".workflow-action-button", async function () {
                            const action = $(this).data("action");
                            showWorkflowConfirmationDialog(frm, dialog, action);
                        });
                    }
                }
            },
        });
    } else {
        dialog.set_primary_action(__("Save"), function () {
            showConfirmationDialog(frm, dialog);
        });
    }
}

// PROCESS WORKFLOW ACTION
async function processWorkflowAction(frm, dialog, action) {
    try {
        if (frm.is_dirty()) {
            await frm.save();   // this will throw error if mandatory missing
        }

        let response = await frappe.call({
            method: "nit_hrms.nit_hrms.utils.workflow.update_document_status",
            args: {
                doctype: frm.doc.doctype,
                doc_name: frm.doc.name,
                action: action,
                attachment: "",
                remarks: frm.doc.remarks_by_approvers || "Saved correction"
            },
        });

        if (!response.exc) {
            await frm.reload_doc();
            dialog.hide();
            if (action != "Save"){
                frappe.set_route("app/appraisal-performance");
            }
        }
    } catch (error) {
        frappe.msgprint({
            title: __("Error"),
            indicator: "red",
            message: __("Could not save the form. Please check for mandatory fields."),
        });
    }
}

async function fetchDocDetailsAndShowOverlay(frm) {
    let docData = await frappe.db.get_value("NIT Employee Promotion", frm.doc.name, [
        "workflow_state",
    ]);

    let workflowState = docData.message.workflow_state || "";
    showSuccessOverlay(frm.doc.name, workflowState);
}

function showSuccessOverlay(formId, workflowState) {
    let message =
        `${__("Employee Promotion List with ID")} <b style="color:#164897;">${formId}</b> ${__(
                  "has been Successfully Created."
              )}`;

    let overlay = document.createElement("div");
    overlay.id = "overlay";
    overlay.style = `
        position: fixed; top:0; left:0; width:100%; height:100%;
        background: rgba(0,0,0,0.5); z-index:9999;
        display:flex; justify-content:center; align-items:center;
    `;

    overlay.innerHTML = `
        <div style="background:white; padding:20px; border-radius:8px; text-align:center;">
            <p>${message}</p>
            <br/>
            <button id="redirect-button" style="
                padding:10px 20px; background:#164897; color:white;
                border:none; border-radius:5px; cursor:pointer;">
                ${__("OK")}
            </button>
        </div>
    `;

    document.body.appendChild(overlay);

    document.getElementById("redirect-button").onclick = function () {
        document.body.removeChild(overlay);
        if (workflowState !="Saved"){
            frappe.set_route("app/appraisal-performance");
        }
        
    };
}

// CONFIRMATION POPUP
function showConfirmationDialog(frm, parentDialog) {
    const confirmationDialog = new frappe.ui.Dialog({
        fields: [
            {
                fieldname: "confirmation_message",
                fieldtype: "HTML",
                options: `
                    <div style="text-align:center; font-size:21px; color:var(--primary); margin-bottom:20px;">
                        ${__("Do you want to Confirm?")}
                    </div>`,
            },
        ],
    });

    appendConfirmationButtons(confirmationDialog, frm, parentDialog);
    confirmationDialog.show();
}

function appendConfirmationButtons(dialog, frm, parentDialog) {
    dialog.$wrapper.find(".modal-body").append(`
        <div style="display:flex; justify-content:center; gap:20px; margin-top:20px;">
            <button class="btn btn-secondary btn-no" style="width:177px; height:40px;">${__("No")}</button>
            <button class="btn btn-primary btn-yes" style="width:177px; height:40px;">${__("Yes")}</button>
        </div>
    `);

    dialog.$wrapper.find('.btn-yes').on('click', async function () {
        try {
            await frm.save();

            dialog.hide();
            parentDialog.hide();
            fetchDocDetailsAndShowOverlay(frm);

        } catch (err) {
            frappe.msgprint({
                title: __('Error'),
                indicator: 'red',
                message: __('Could not save the form. Please fix errors.')
            });
        }
    });

    dialog.$wrapper.find(".btn-no").on("click", function () {
        const action = $(this).data('action');
        dialog.hide();
    });
}
function showWorkflowConfirmationDialog(frm, parentDialog, action) {
    const confirmDialog = new frappe.ui.Dialog({
        title: __("Confirm Action"),
        fields: [
            {
                fieldtype: "HTML",
                fieldname: "message",
                options: `
                    <div style="text-align:center; font-size:18px; color:#f5740cf8; margin-bottom:20px;">
                        ${__("Do you want to ")} <b>${action}</b> ?
                    </div>
                `
            }
        ]
    });
    // blue color - #164897
    confirmDialog.$wrapper.find(".modal-body").append(`
        <div style="display:flex; justify-content:center; gap:20px; margin-top:20px;">
            <button class="btn btn-secondary btn-no" style="width:150px;">${__("No")}</button>
            <button class="btn btn-primary btn-yes" style="width:150px;">${__("Yes")}</button>
        </div>
    `);
    confirmDialog.$wrapper.find('.btn-yes').on('click', async function () {
        if (frm.doc.workflow_state != "Saved"){
            let remarks = frm.doc.remarks_by_approvers;
            if (!remarks || remarks.trim() === "") {
                frappe.msgprint({
                    title: __("Missing Remarks"),
                    indicator: "red",
                    message: __("Please enter remarks before proceeding.")
                });
                return;
            }
        }
        

        confirmDialog.hide();
        await processWorkflowAction(frm, parentDialog, action);
    });

    confirmDialog.$wrapper.find('.btn-no').on('click', function () {
        confirmDialog.hide();
    });

    confirmDialog.show();
}
function breadcrumb_setting(){
	if(frappe.session.user !== "Administrator"){
		frappe.breadcrumbs.clear();
	}
}
