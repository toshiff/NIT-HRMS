// Copyright (c) 2026, VIPL and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Pay Commission", {
// 	refresh(frm) {

// 	},
// });
frappe.ui.form.on('Salary Component CT', {
    salary_component: function(frm, cdt, cdn) {
        // nothing needed here, filter is set below
    }
});

// Set query for child table link field
frappe.ui.form.on("Pay Commission", {
    setup: function(frm) {
        frm.set_query('salary_component', 'salary_component', function() {
            return {
                filters: {
                    statistical_component: 1
                }
            };
        });
    }
});
