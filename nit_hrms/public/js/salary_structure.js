frappe.ui.form.on("Salary Structure", {
    refresh: function(frm) {
        set_employee_filter(frm);
        frm.remove_custom_button('Preview Salary Slip', 'Actions');
    },

    custom_structure_category: function(frm) {
        set_employee_filter(frm);
    }
});

function set_employee_filter(frm) {

    if (!frm.doc.custom_structure_category) return;

    if (frm.doc.custom_structure_category === "Salary") {

        frm.set_query("custom_employee", function() {
            return {
                filters: {
                    status: "Active",
                    custom_is_pensioner: 0
                }
            };
        });

    } else if (frm.doc.custom_structure_category === "Pension") {

        frm.set_query("custom_employee", function() {
            return {
                filters: {
                    status: "Active",
                    custom_is_pensioner: 1
                }
            };
        });

    }
}