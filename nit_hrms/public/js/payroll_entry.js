frappe.ui.form.on("Payroll Entry", {

    refresh(frm) {

        if (frm.is_new()) return;

        frm.page.remove_inner_button("Get Employees");

        setTimeout(() => add_above_table_button(frm), 300);
    }
});


function add_above_table_button(frm) {

    const grid = frm.fields_dict["employees"].grid;

    if (!grid || !grid.wrapper) return;

    grid.wrapper.find(".strict-get-emp-btn").remove();


    /* ---------- Button Style ---------- */

    if (!document.getElementById("nit-red-btn-style")) {

        $("<style id='nit-red-btn-style'>")
            .text(`
                .nit-red-btn {
                    background-color: #88eedd;
                    border: 1px solid #d32f2f;
                    color: #0a0202;
                    font-weight: 600;
                    border-radius: 6px;
                    padding: 6px 16px;
                    font-size: 13px;
                    cursor:pointer;
                }

                .nit-red-btn:hover {
                    background-color: #cdf5ee;
                    border-color: #c62828;
                    color: #181616;
                }

                .nit-red-btn i {
                    margin-right: 6px;
                }
            `)
            .appendTo("head");
    }


    /* ---------- Create Button ---------- */

    const btn = $(`
        <div class="mb-2 strict-get-emp-btn">
            <button class="btn btn-sm nit-red-btn">
                <i class="fa fa-users"></i>
                Get Employees
            </button>
        </div>
    `);


    grid.wrapper.prepend(btn);


    /* ---------- Button Click Logic ---------- */

    btn.find("button").on("click", function () {

        if (!frm.doc.custom_payroll_type) {
            frappe.msgprint({
                title: "Mandatory",
                message: "Please select Payroll Type",
                indicator: "red"
            });
            return;
        }


        frappe.call({

            method: "nit_hrms.validate.payroll_entry.get_filtered_employees",

            args: {
                payroll_entry: frm.doc.name,
                payroll_type: frm.doc.custom_payroll_type,
                branch: frm.doc.branch,
                department: frm.doc.department,
                designation: frm.doc.designation,
                grade: frm.doc.grade
            },

            freeze: true,
            freeze_message: "Fetching Employees...",

            callback: function(r) {

                if (!r.message || r.message.length === 0) {

                    frappe.msgprint("No employees found.");
                    return;
                }

                frm.clear_table("employees");

                r.message.forEach(emp => {

                    let row = frm.add_child("employees");

                    row.employee = emp.name;
                    row.employee_name = emp.employee_name;
                    row.department = emp.department;
                    row.designation = emp.designation;

                });

                frm.refresh_field("employees");

                frappe.show_alert({
                    message: "Employees loaded successfully",
                    indicator: "green"
                });

            }
        });
    });
}