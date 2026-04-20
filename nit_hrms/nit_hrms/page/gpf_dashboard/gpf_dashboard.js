frappe.pages['gpf-dashboard'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'GPF Dashboard',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;

    // -------------------------------------------------
    // FILTERS
    // -------------------------------------------------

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

    const filter_row = $('<div class="row mb-3"></div>').appendTo(page.body);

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

    // Buttons

    $(`
        <div class="text-right mb-3">
            <button class="btn btn-secondary" id="clear_btn">Clear</button>
            <button class="btn btn-primary ml-2" id="search_btn">
                <i class="fa fa-search"></i> Search
            </button>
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

    // -------------------------------------------------
    // LOAD DATA
    // -------------------------------------------------

    function load_data(page) {

        page.body.find('.result-area').remove();

        frappe.call({
            method: "nit_hrms.nit_hrms.page.gpf_dashboard.gpf_dashboard.get_gpf_passbook",
            args: {
                employee: page.employee.get_value(),
                from_date: page.from_date.get_value(),
                to_date: page.to_date.get_value(),
                page: page.current_page,
                page_size: page.page_size
            },
            freeze: true,
            callback: r => {
                if (!r.message) return;
                render_dashboard(page, r.message);
            }
        });
    }

    // -------------------------------------------------
    // RENDER DASHBOARD
    // -------------------------------------------------

    function render_dashboard(page, data) {

        const container = $('<div class="result-area"></div>').appendTo(page.body);

        // ================= SUMMARY CARDS =================

        const cards = $(`
            <div class="row mb-3">

                <div class="col-md-3">
                    <div class="gpf-card balance">
                        <h6>Current Balance</h6>
                        <h3>${format_currency(data.current_balance)}</h3>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="gpf-card contrib">
                        <h6>Total Contribution</h6>
                        <h3>${format_currency(data.total_contribution || 0)}</h3>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="gpf-card withdraw">
                        <h6>Total Withdrawals</h6>
                        <h3>${format_currency(data.total_withdrawal || 0)}</h3>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="gpf-card interest">
                        <h6>Interest Earned</h6>
                        <h3>${format_currency(data.total_interest || 0)}</h3>
                    </div>
                </div>

            </div>
        `).appendTo(container);

        // ================= ACTION BUTTONS =================

        const actions = $(`
            <div class="mb-3 text-right">
                <button class="btn btn-success" id="export_excel">
                    <i class="fa fa-file-excel-o"></i> Excel
                </button>

                <button class="btn btn-info ml-2" id="print_statement">
                    <i class="fa fa-print"></i> Statement
                </button>
            </div>
        `).appendTo(container);

        $('#export_excel').on('click', () => {
            open_url_post(
                '/api/method/nit_hrms.nit_hrms.page.gpf_dashboard.gpf_dashboard.get_gpf_passbook',
                {
                    export: 1,
                    employee: page.employee.get_value()
                }
            );
        });

		$('#print_statement').on('click', () => {

			const employee = page.employee.get_value();
			const from_date = page.from_date.get_value();
			const to_date = page.to_date.get_value();

			if (!employee) {
				frappe.msgprint("Please select Employee");
				return;
			}
			window.open(
				`/api/method/nit_hrms.validate.gpf.generate_gpf_statement`
				+ `?employee=${employee}`
				+ `&from_date=${from_date || ""}`
				+ `&to_date=${to_date || ""}`,
				"_blank"
			);
		});


        // ================= PASSBOOK TABLE =================

        const table_wrapper = $('<div class="shadow-sm"></div>').appendTo(container);

        new frappe.DataTable(table_wrapper[0], {
            columns: [
                { name: "Date", id: "posting_date", width: 120 },
                { name: "Transaction", id: "transaction_type", width: 240 },
                { name: "Addition", id: "addition", width: 150 },
                { name: "Deduction", id: "deduction", width: 150 },
                { name: "Balance", id: "balance", width: 180 },
                { name: "Reference", id: "reference", width: 400 }
            ],
            data: data.results,
            serialNoColumn: true
        });

        table_wrapper.css("overflow-x", "auto");

        // ================= PAGINATION =================

        const total_pages = Math.max(1, Math.ceil(data.total / page.page_size));

        const pager = $(`
            <div class="text-center mt-3">
                <button class="btn btn-outline-primary prev">Prev</button>
                <span class="mx-2">Page ${page.current_page} of ${total_pages}</span>
                <button class="btn btn-outline-primary next">Next</button>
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

    // -------------------------------------------------
    // CUSTOM STYLES
    // -------------------------------------------------

    $(`<style>

    .gpf-card {
        background: white;
        padding: 15px;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }

    .gpf-card.balance { border-left: 5px solid #28a745; }
    .gpf-card.contrib { border-left: 5px solid #007bff; }
    .gpf-card.withdraw { border-left: 5px solid #dc3545; }
    .gpf-card.interest { border-left: 5px solid #ffc107; }

    </style>`).appendTo(page.body);
};
