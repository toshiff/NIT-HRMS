frappe.pages['gpf-dashboard'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'GPF Passbook',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;

    // ---------------- Filters ----------------

    const filters = [
        {
            fieldname: "employee",
            label: __("Employee"),
            fieldtype: "Link",
            options: "Employee",
            reqd: 1
        },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date" }
    ];

    const filter_row = $('<div class="row"></div>').appendTo(page.body);

    filters.forEach(f => {
        const col = $('<div class="col-md-3"></div>').appendTo(filter_row);

        const field = frappe.ui.form.make_control({
            df: f,
            parent: col,
            render_input: true
        });

        field.refresh();
        page[f.fieldname] = field;
    });

    // ---------------- Buttons ----------------

    const btn_group = $(`
        <div class="text-right mb-3">
            <button class="btn btn-secondary" id="clear_btn">Clear</button>
            <button class="btn btn-primary ml-2" id="search_btn">Search</button>
        </div>
    `).appendTo(page.body);

    $('#search_btn').on('click', () => {
        if (!page.employee.get_value()) {
            frappe.msgprint("Please select Employee");
            return;
        }
        page.current_page = 1;
        load_data(page);
    });

    $('#clear_btn').on('click', () => {
        filters.forEach(f => page[f.fieldname].set_value(''));
        page.body.find('.result-area').remove();
    });

    // -----------------------------------------------------

    function load_data(page) {

        page.body.find('.result-area').remove();

        frappe.call({
            method: "nit_hrms.nit_hrms.page.gpf_passbook.gpf_passbook.get_gpf_passbook",
            args: {
                employee: page.employee.get_value(),
                from_date: page.from_date.get_value(),
                to_date: page.to_date.get_value(),
                page: page.current_page,
                page_size: page.page_size
            },
            freeze: true,
            callback: function(r) {

                if (!r.message) return;

                render_results(page, r.message);
            }
        });
    }

    // -----------------------------------------------------

    function render_results(page, data) {

        const container = $('<div class="result-area"></div>').appendTo(page.body);

        // ------- Summary -------

        $(`
            <div class="alert alert-info">
                <b>Current GPF Balance:</b> ₹ ${data.current_balance}
            </div>
        `).appendTo(container);

        // ------- Export -------

        const export_btn = $(`
            <button class="btn btn-success mb-2">
                Export to Excel
            </button>
        `).appendTo(container);

        export_btn.on('click', () => {
            open_url_post(
                '/api/method/nit_hrms.nit_hrms.page.gpf_passbook.gpf_passbook.get_gpf_passbook',
                { export: 1, employee: page.employee.get_value() }
            );
        });

        // ------- DataTable -------

        const table = new frappe.DataTable(container[0], {
            columns: [
                { name: "Date", id: "posting_date", width: 110 },
                { name: "Transaction", id: "transaction_type", width: 180 },
                { name: "Addition", id: "addition", width: 120 },
                { name: "Deduction", id: "deduction", width: 120 },
                { name: "Balance", id: "balance", width: 140 },
                { name: "Reference", id: "reference", width: 160 }
            ],
            data: data.results,
            serialNoColumn: true
        });

        // ------- Pagination -------

        const total_pages = Math.ceil(data.total / page.page_size);

        const pager = $(`
            <div class="text-center mt-3">
                <button class="btn btn-secondary prev">Prev</button>
                Page ${page.current_page} of ${total_pages}
                <button class="btn btn-secondary next">Next</button>
            </div>
        `).appendTo(container);

        pager.find('.prev').prop('disabled', page.current_page <= 1);
        pager.find('.next').prop('disabled', page.current_page >= total_pages);

        pager.find('.prev').on('click', () => {
            page.current_page--;
            load_data(page);
        });

        pager.find('.next').on('click', () => {
            page.current_page++;
            load_data(page);
        });
    }
};
