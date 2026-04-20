frappe.ui.form.on("Employee", {
    refresh(frm) {
        frm.set_query("department", function () {
            return {
                filters: {
                    company: frm.doc.company,
                    custom_is_active: 1      
                }
            };
        });

        frm.set_query("designation", function () {
            return {
                filters: {
                    custom_active: 1
                }
            };
        });

        // Show button only if interval is set
        if (frm.doc.custom_suspension_interval) {

            frm.add_custom_button(__('Apply Suspension'), function() {

                // Basic validation
                if (!frm.doc.custom_first_suspension_date) {
                    frappe.msgprint("Please enter First Suspension Date");
                    return;
                }

                frappe.confirm(
                    "Are you sure you want to apply suspension?",
                    function() {

                        frappe.call({
                            method: "nit_hrms.validate.employee.apply_dynamic_suspension",
                            args: {
                                employee: frm.doc.name
                            },
                            freeze: true,
                            freeze_message: "Applying Suspension...",

                            callback: function(r) {
                                frappe.msgprint("Suspension Applied Successfully");
                                frm.reload_doc();
                            }
                        });

                    }
                );

            });
        }
    
    }
});