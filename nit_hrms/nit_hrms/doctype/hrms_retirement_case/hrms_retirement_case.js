// Copyright (c) 2026, VIPL and contributors
// For license information, please see license.txt

frappe.ui.form.on("HRMS Retirement Case", {

    refresh(frm) {

        // =====================================
        // CALCULATE PENSION BUTTON (your code)
        // =====================================

        if (!frm.is_new() && frm.doc.workflow_state == "Draft") {

            frm.add_custom_button("Calculate Pension", () => {

                frappe.call({
                    method: "nit_hrms.nit_hrms.doctype.hrms_retirement_case.hrms_retirement_case.calculate_retirement_case",
                    args: { docname: frm.doc.name },
                    callback: () => {
                        frm.reload_doc();
                        frappe.msgprint("Pension Calculated");
                    }
                });

            }).addClass("btn-primary");

        }

        // =====================================
        // SHOW ACTION BUTTON ONLY AFTER SAVE
        // =====================================

        if (!frm.is_new()) {

            // Hide default workflow buttons
            $(".actions-btn-group").hide();

            add_action_button(frm);

        }

    },

    date_of_joining: calculate_service,
    retirement_date: calculate_service

});

function calculate_service(frm) {

    if (!frm.doc.date_of_joining || !frm.doc.retirement_date) return;

    let doj = moment(frm.doc.date_of_joining);
    let dor = moment(frm.doc.retirement_date);

    if (dor.isBefore(doj)) {
        frappe.msgprint("Retirement date cannot be before joining date");
        return;
    }

    let years = dor.diff(doj, 'years');
    doj.add(years, 'years');

    let months = dor.diff(doj, 'months');
    doj.add(months, 'months');

    let days = dor.diff(doj, 'days');

    frm.set_value("service_years", years);
    frm.set_value("service_months", months);
    frm.set_value("service_days", days);
}

function setup_custom_workflow_ui(frm) {

    // Save allowed only in Draft
    if (frm.doc.workflow_state !== "Draft") {
        frm.disable_save();
    }

    $(".actions-btn-group").hide();

    add_action_button(frm);
}

function add_action_button(frm) {

    // Prevent duplicate buttons on refresh
    frm.page.remove_inner_button("Action");

    frm.add_custom_button("Action", () => {
        show_preview(frm);
    });

    frm.custom_buttons["Action"]
        .removeClass("btn-default")
        .addClass("btn-primary");
}
function show_preview(frm) {

    const preview_html = `
        <div style="font-size: 13px;">
            ${generate_retirement_details(frm)}
        </div>
    `;

    const dialog = new frappe.ui.Dialog({
        title: "Retirement Case",
        fields: [
            { fieldname: "preview_html", fieldtype: "HTML", options: preview_html },
            { fieldname: "workflow_buttons", fieldtype: "HTML" }
        ],
        size: "extra-large"
    });

    generate_workflow_action_buttons(frm, dialog);

    dialog.show();

    setTimeout(() => {
        dialog.$wrapper.find(".preview-remarks-input")
            .on("input", function () {
                frm.set_value("remarks_by_approvers", $(this).val());
            });
    }, 300);
}

function generate_retirement_details(frm) {

    return `
        <h4><b>Employee Details</b></h4>
        <div class="row">

            <div class="col-md-4">
                <label>Employee</label>
                <input class="form-control" readonly value="${frm.doc.employee_id || ""}">
            </div>

            <div class="col-md-4">
                <label>Department</label>
                <input class="form-control" readonly value="${frm.doc.department || ""}">
            </div>

        </div>

        <br>

        ${generateRemarksSection(frm)}
        ${generateApprovalHistory(frm)}
    `;
}

function generateRemarksSection(frm) {

    if (frm.doc.workflow_state === "Draft") {

        return `
            <h4>Remarks</h4>
            <textarea class="form-control" style="height:120px;">
                ${frm.doc.remarks || ""}
            </textarea>
            <hr>
        `;
    }

    return `
        <h4><b>Approver Remarks <span style="color:red">*</span></b></h4>
        <textarea
            class="form-control preview-remarks-input"
            style="height:120px;">
            ${frm.doc.remarks_by_approvers || ""}
        </textarea>
        <hr>
    `;
}
function generateApprovalHistory(frm) {

    const rows = frm.doc.hrms_approval_workflow_track || [];

    if (!rows.length) return "";

    let html = `
        <h4><b>Approval History</b></h4>
        <table class="table table-bordered">
            <thead>
                <tr>
                    <th>Action By</th>
                    <th>Remarks</th>
                    <th>Date Time</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
    `;

    rows.forEach(r => {

        html += `
            <tr>
                <td>${r.action_by || ""}</td>
                <td>${r.remarks || ""}</td>
                <td>${frappe.format(r.submittedcomment_datetime,
                    { fieldtype: "Datetime" })}</td>
                <td>${r.verification_type || ""}</td>
            </tr>
        `;
    });

    html += `</tbody></table><hr>`;

    return html;
}
function generate_workflow_action_buttons(frm, dialog) {

    frappe.call({
        method: "nit_hrms.nit_hrms.utils.workflow.get_action",
        args: {
            doctype: frm.doc.doctype,
            docname: frm.doc.name
        },
        callback(r) {

            if (!r.message?.length) return;

            let buttons = r.message.map(action => `
                <button class="workflow-btn btn btn-primary mr-2"
                        data-action="${action}">
                    ${action}
                </button>
            `).join("");

            dialog.fields_dict.workflow_buttons.$wrapper.html(`
                <div style="text-align:right;">
                    ${buttons}
                </div>
            `);

            dialog.$wrapper.on("click", ".workflow-btn", function () {

                const action = $(this).data("action");
                showWorkflowConfirmationDialog(frm, dialog, action);
            });
        }
    });
}
function showWorkflowConfirmationDialog(frm, dialog, action) {

    const d = new frappe.ui.Dialog({
        title: "Confirm Action",
        fields: [{
            fieldtype: "HTML",
            options: `
                <div style="text-align:center; font-size:18px;">
                    Do you want to <b>${action}</b> ?
                </div>
            `
        }]
    });

    d.$wrapper.find(".modal-body").append(`
        <div style="text-align:center; margin-top:20px;">
            <button class="btn btn-secondary btn-no">No</button>
            <button class="btn btn-primary btn-yes">Yes</button>
        </div>
    `);

    d.$wrapper.find(".btn-yes").on("click", async function () {

        if (frm.doc.workflow_state !== "Draft") {

            if (!frm.doc.remarks_by_approvers) {
                frappe.msgprint("Remarks required");
                return;
            }
        }

        d.hide();

        await processWorkflowAction(frm, dialog, action);
    });

    d.$wrapper.find(".btn-no").on("click", () => d.hide());

    d.show();
}
async function processWorkflowAction(frm, dialog, action) {


    let response = await frappe.call({
        method: "nit_hrms.nit_hrms.utils.workflow.update_document_status",
        args: {
            doctype: frm.doc.doctype,
            doc_name: frm.doc.name,
            action: action,
            attachment: "",
            remarks: frm.doc.remarks_by_approvers || "Updated"
        },
    });

    if (!response.exc) {

        await frm.reload_doc();
        dialog.hide();

        // ✅ Redirect ONLY if NOT Draft
        if (frm.doc.workflow_state &&
            frm.doc.workflow_state !== "Draft") {

            frappe.set_route("/app/retirement");
        }
    }
}