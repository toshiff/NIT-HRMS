frappe.ui.form.on("Salary Structure Assignment", {
    refresh: function(frm) {
        frm.remove_custom_button('Preview Salary Slip', 'Actions');
    },
});