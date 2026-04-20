frappe.ui.form.on('Loan Application', {

    loan_amount(frm) {

        if (!frm.doc.applicant) return;

        frappe.call({
            method: "nit_hrms.gpf.get_current_gpf_balance",
            args: { employee: frm.doc.applicant },
            callback: function(r) {

                let balance = r.message || 0;
                let max_allowed = balance * 0.75;

                if (frm.doc.loan_amount > max_allowed) {

                    frappe.msgprint(`
                        Maximum GPF advance allowed is ₹ ${max_allowed.toLocaleString()}
                    `);

                    frm.set_value("loan_amount", max_allowed);
                }
            }
        });
    }
});
