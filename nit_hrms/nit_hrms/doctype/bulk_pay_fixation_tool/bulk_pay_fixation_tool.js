frappe.ui.form.on("Bulk Pay Fixation Tool", {
	refresh(frm) {
        custom_action_button(frm);
	},
    get_employees: function(frm) {
        run_fetch(frm);
    },
});

function run_fetch(frm) {
    frappe.call({
        method: "fetch_employees",
        doc: frm.doc,
        freeze: true,
        freeze_message: "Fetching employees..."
    }).then(r => {
        if (r.message) {
            frm.clear_table("employee_fixation");

            (r.message.employee_fixation || []).forEach(row => {
                let child = frm.add_child("employee_fixation");
                Object.assign(child, row);
            });

            frm.refresh_field("employee_fixation");
        }
    });
}

function custom_action_button(frm){

    // CALCULATE FIXATION

    frm.add_custom_button(__("Calculate Fixation"), function () {

        if (frm.doc.workflow_state && frm.doc.workflow_state !== "Draft") {
            frappe.msgprint("You can only calculate in Draft state");
            return;
        }

        if (!frm.doc.employee_fixation || frm.doc.employee_fixation.length === 0) {
            frappe.msgprint("Please fetch employees first");
            return;
        }

        frappe.call({
            method: 'calculate_fixation',
            doc: frm.doc,
            freeze: true,
            freeze_message: 'Calculating Fixation...'
        }).then(() => {
            frm.refresh_field("employee_fixation");
            frappe.msgprint('Fixation calculated for existing employees');
        });

    });

    frm.custom_buttons[__("Calculate Fixation")]
        .removeClass("btn-default")
        .addClass("btn-primary");


    // PROCESS FIXATION

    frm.add_custom_button(__("Process Fixation"), function () {

        if (frm.doc.workflow_state !== "Approved") {
            frappe.msgprint("Document must be Approved before processing");
            return;
        }

        if (!frm.doc.employee_fixation || frm.doc.employee_fixation.length === 0) {
            frappe.msgprint("Please calculate fixation first");
            return;
        }

        if (frm.doc.is_processed) {
            frappe.msgprint("Already processed");
            return;
        }

        frappe.confirm(
            'This will update Salary Structure Assignment Basic for employees. Continue?',
            () => {
                frappe.call({
                    method: 'process_fixation',
                    doc: frm.doc,
                    freeze: true,
                    freeze_message: 'Processing Salary Fixation...'
                }).then(() => {
                    frappe.msgprint('Salary fixation processed successfully');
                    frm.reload_doc();
                });
            }
        );
    });

    frm.custom_buttons[__("Process Fixation")]
        .removeClass("btn-default")
        .addClass("btn-primary");


    // GENERATE ARREAR (NEW)

    frm.add_custom_button(__("Generate Arrear"), function () {

        if (!frm.doc.is_processed) {
            frappe.msgprint("Please process fixation first");
            return;
        }

        frappe.call({
            method: "create_arrear_payment",
            doc: frm.doc,
            freeze: true,
            freeze_message: "Creating arrear..."
        }).then(() => {
            frappe.msgprint("Arrear created successfully");
        });

    });

    frm.custom_buttons[__("Generate Arrear")]
        .removeClass("btn-default")
        .addClass("btn-primary");


    // EXPORT EXCEL
    
    frm.add_custom_button(__("Download Arrear Excel"), function () {

        let url = `/api/method/nit_hrms.nit_hrms.doctype.bulk_pay_fixation_tool.bulk_pay_fixation_tool.export_arrear_excel?name=${frm.doc.name}`;

        window.open(url);

    });
}