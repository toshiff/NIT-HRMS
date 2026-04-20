frappe.ui.form.on("Salary Slip", {

    refresh(frm) {
        if (frm.doc.docstatus === 1) {

            let btn = frm.add_custom_button('Download Salary Slip', () => {
                download_custom_salary_slip(frm);
            });

            btn.css({
                "background-color": "#28a745",
                "color": "white",
                "font-weight": "bold"
            });
        }
    }
});

function download_custom_salary_slip(frm) {
    window.open(
        `/api/method/nit_hrms.validate.payroll.download_salary_slip_pdf?docname=${frm.doc.name}`
    );
}