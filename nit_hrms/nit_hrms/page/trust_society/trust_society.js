frappe.pages['trust-society'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Trust Society Report',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;

    // ---------------- Filters ----------------

    const filters = [

        {
            fieldname: "company",
            label: __("Company"),
            fieldtype: "Link",
            options: "Company",
            reqd: 1
        },

        {
            fieldname: "month",
            label: __("Month"),
            fieldtype: "Select",
            options: [
                "", "January","February","March","April","May","June",
                "July","August","September","October","November","December"
            ],
            reqd: 1
        },

        {
            fieldname: "year",
            label: __("Year"),
            fieldtype: "Int",
            reqd: 1,
            default: new Date().getFullYear()
        }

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

            <button class="btn btn-secondary" id="clear_btn">
                Clear
            </button>

            <button class="btn btn-primary ml-2" id="search_btn">
                Search
            </button>

            <button class="btn btn-success ml-2" id="export_btn">
                Export Excel
            </button>

        </div>
    `).appendTo(page.body);


    // ---------------- Search ----------------

    $('#search_btn').on('click', () => {

        if (!page.company.get_value()) {
            frappe.msgprint("Please select Company");
            return;
        }

        page.current_page = 1;
        load_data(page);
    });


    // ---------------- Clear ----------------

    $('#clear_btn').on('click', () => {

        filters.forEach(f => page[f.fieldname].set_value(''));
        page.body.find('.result-area').remove();

    });


    // ---------------- Export Excel ----------------

    $('#export_btn').on('click', () => {

        if (!page.company.get_value()) {
            frappe.msgprint("Please select Company");
            return;
        }

        open_url_post(
            '/api/method/nit_hrms.nit_hrms.page.trust_society.trust_society.get_trust_society_report',
            {
                export: 1,
                company: page.company.get_value(),
                month: page.month.get_value(),
                year: page.year.get_value()
            }
        );

    });


    // -----------------------------------------------------

    function load_data(page) {

        page.body.find('.result-area').remove();

        frappe.call({

            method: "nit_hrms.nit_hrms.page.trust_society.trust_society.get_trust_society_report",

            args: {
                company: page.company.get_value(),
                month: page.month.get_value(),
                year: page.year.get_value(),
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
                <b>Total Principal:</b> ₹ ${data.total_principal}
                &nbsp;&nbsp;&nbsp;
                <b>Total Interest:</b> ₹ ${data.total_interest}
                &nbsp;&nbsp;&nbsp;
                <b>Total Subscription:</b> ₹ ${data.total_subscription}
            </div>
        `).appendTo(container);


        // ------- DataTable -------

        new frappe.DataTable(container[0], {

            columns: [

                { name: "Employee", id: "employee", width: 150 },

                { name: "Employee Name", id: "employee_name", width: 220 },

                { name: "Principal", id: "principal", width: 140 },

                { name: "Interest", id: "interest", width: 140 },

                { name: "Subscription", id: "subscription", width: 140 },

                { name: "Total", id: "total", width: 140 }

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