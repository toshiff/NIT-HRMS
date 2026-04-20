frappe.pages['salary-slip-bulk-dow'].on_page_load = function(wrapper) {

    let page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Salary Slip Bulk Download',
        single_column: true
    });

    let department = page.add_field({
        label: 'Department',
        fieldtype: 'Link',
        options: 'Department'
    });

    let month = page.add_field({
        label: 'Month',
        fieldtype: 'Select',
        options: ['01','02','03','04','05','06','07','08','09','10','11','12']
    });

    let year = page.add_field({
        label: 'Year',
        fieldtype: 'Int',
        default: new Date().getFullYear()
    });

    page.add_button('Download Salary Slips', () => {
        window.open(
            `/api/method/nit_hrms.validate.payroll.download_bulk_salary_slips?department=${department.get_value()}&month=${month.get_value()}&year=${year.get_value()}`
        );
    });
};