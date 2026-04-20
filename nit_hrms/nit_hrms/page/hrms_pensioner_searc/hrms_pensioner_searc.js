frappe.pages['hrms-pensioner-searc'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Pensioner Search',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;

    // ---------------- Filters ----------------

    const filters = [
        {
            fieldname: "ppo_number",
            label: __("PPO Number"),
            fieldtype: "Data"
        },
        {
            fieldname: "employee",
            label: __("Employee"),
            fieldtype: "Link",
            options: "Employee"
        },
        {
            fieldname: "status",
            label: __("Status"),
            fieldtype: "Select",
            options: ["", "Active", "Deceased"]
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
            <button class="btn btn-secondary" id="clear_btn">Clear</button>
            <button class="btn btn-primary ml-2" id="search_btn">Search</button>
        </div>
    `).appendTo(page.body);

    $('#search_btn').on('click', () => {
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
            method: "nit_hrms.nit_hrms.page.hrms_pensioner_searc.hrms_pensioner_searc.get_pensioners",
            args: {
                ppo_number: page.ppo_number.get_value(),
                employee: page.employee.get_value(),
                status: page.status.get_value(),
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

        const table = new frappe.DataTable(container[0], {

            columns: [

                {
				name: "PPO Number",
					id: "ppo_number",
					width: 160,

					format(value, row, column, data) {

						if (!data.name) return value;

					return `
						<a style="color:#1a73e8; cursor:pointer;"
						onclick="frappe.set_route('Form','HRMS Pensioner','${data.name}')">
							${value || ""}
						</a>
					`;
					}
                },

                { name: "Employee", id: "employee", width: 220 },
                { name: "Status", id: "status", width: 120 },
                { name: "Current Pension", id: "current_pension", width: 160 },
                { name: "DA Amount", id: "da_amount", width: 140 },
                { name: "Additional Pension", id: "additional_pension", width: 180 },
                { name: "Gross Pension", id: "gross_pension", width: 160 }
            ],

            data: data.results,
            serialNoColumn: true,
            layout: "fixed"
        });

        // Pagination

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