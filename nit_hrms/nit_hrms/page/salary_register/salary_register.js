frappe.pages['salary-register'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Salary Register',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;
    page.total_results = 0;

    const filters = [
        { fieldname: "company", label: "Organization", fieldtype: "Link", options: "Company", reqd: 1 },
        { fieldname: "department", label: "Department", fieldtype: "Link", options: "Department" },
        { fieldname: "designation", label: "Designation", fieldtype: "Link", options: "Designation" },
        { fieldname: "month", label: "Month", fieldtype: "Select", options: ["01","02","03","04","05","06","07","08","09","10","11","12"], reqd: 1 },
        { fieldname: "year", label: "Year", fieldtype: "Int", reqd: 1 }
    ];

    const filter_row = $('<div class="row mb-3"></div>').appendTo(page.body);

    filters.forEach(df => {
        const field = frappe.ui.form.make_control({
            df,
            parent: $('<div class="col-md-2"></div>').appendTo(filter_row),
            render_input: true
        });

        field.refresh();
        page[df.fieldname] = field;
    });

    const button_row = $('<div class="mb-3"></div>').appendTo(page.body);

    $('<button class="btn btn-primary mr-2">Search</button>')
    .appendTo(button_row)
    .on('click', function(){
        page.current_page = 1;
        load_data();
    });

    $('<button class="btn btn-success">Export Excel</button>')
    .appendTo(button_row)
    .on('click', function(){

        open_url_post(
            "/api/method/nit_hrms.nit_hrms.page.salary_register.salary_register.export_salary_register_excel",
            {
                company: page.company.get_value(),
                department: page.department.get_value(),
                designation: page.designation.get_value(),
                month: page.month.get_value(),
                year: page.year.get_value()
            }
        );

    });

    function load_data() {

        page.body.find('.result-container').remove();

        frappe.call({
            method: "nit_hrms.nit_hrms.page.salary_register.salary_register.get_salary_register_data",
            args: {
                company: page.company.get_value(),
                department: page.department.get_value(),
                designation: page.designation.get_value(),
                month: page.month.get_value(),
                year: page.year.get_value(),
                page: page.current_page,
                page_size: page.page_size
            },
            freeze: true,
            freeze_message: "Loading...",
            callback: function(r) {

                if(!r.message || !r.message.results.length){
                    frappe.msgprint("No Data Found");
                    return;
                }

                page.total_results = r.message.total_results;

                render_table(
                    r.message.results,
                    r.message.earnings_order,
                    r.message.deductions_order,
                    r.message.loans_order
                );
            }
        });
    }

    function render_table(results, earnings, deductions, loans) {

        const container = $('<div class="result-container"></div>').appendTo(page.body);

        let columns = [{ id: "employee_name", name: "Employee", width: 180 }];

        earnings.forEach(h => columns.push({ id: "E_" + h, name: h, width: 120 }));
        deductions.forEach(h => columns.push({ id: "D_" + h, name: h, width: 120 }));
        loans.forEach(h => columns.push({ id: "L_" + h, name: h, width: 120 }));

        columns.push({ id: "gross_pay", name: "Gross Pay", width: 120 });
        columns.push({ id: "total_deductions", name: "Deductions", width: 120 });
        columns.push({ id: "total_loans", name: "Loans", width: 120 });
        columns.push({ id: "net_pay", name: "Net Pay", width: 120 });

        let data = results.map(r => {

            let row = {
                employee_name: r.employee_name,
                gross_pay: r.gross_pay,
                total_deductions: r.total_deductions,
                total_loans: r.total_loans,
                net_pay: r.net_pay
            };

            earnings.forEach(h => row["E_" + h] = r._earnings[h] || 0);
            deductions.forEach(h => row["D_" + h] = r._deductions[h] || 0);
            loans.forEach(h => row["L_" + h] = r._loans[h] || 0);

            return row;
        });

        new frappe.DataTable(container[0], {
            columns: columns,
            data: data,
            serialNoColumn: true,
            layout: 'fixed'
        });

        create_pagination_controls(container);
    }

    function create_pagination_controls(container){

        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));

        const pagination = $(`
            <div class="text-center mt-3">
                <button class="btn btn-secondary prev-btn">Previous</button>
                <span style="margin:0 10px">Page ${page.current_page} of ${totalPages}</span>
                <button class="btn btn-secondary next-btn">Next</button>
            </div>
        `).appendTo(container);

        pagination.find('.prev-btn')
        .prop("disabled", page.current_page === 1)
        .on("click", function(){
            page.current_page--;
            load_data();
        });

        pagination.find('.next-btn')
        .prop("disabled", page.current_page === totalPages)
        .on("click", function(){
            page.current_page++;
            load_data();
        });
    }

};