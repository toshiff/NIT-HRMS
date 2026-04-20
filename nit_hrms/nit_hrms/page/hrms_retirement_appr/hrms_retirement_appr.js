frappe.pages['hrms-retirement-appr'].on_page_load = function(wrapper) {

    $(wrapper).empty();

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Retirement Case Approval',
        single_column: true
    });

    page.current_page = 1;
    page.page_size = 20;
    page.total_results = 0;

    $(page.body).addClass("page-layout-main-section");

    // ---------------- Filters ----------------

    const search_filters = [

        { fieldname: "company", label: __("Organization"), fieldtype: 'Link', options: "Company", reqd: true },
        { fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
        { fieldname: "employee_id", label: __("Employee"), fieldtype: "Link", options: "Employee" },
        { fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
        { fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },

        {
            fieldname: "workflow_state",
            label: __("Retirement Status"),
            fieldtype: "Select",
            default: "All",
            options: ["All", "Draft", "Submitted", "Approved", "Rejected"]
        }
    ];

    const filter_group = $('<div class="row"></div>').appendTo(page.body);

    search_filters.forEach(filter => {

        const col = $('<div class="col-md-3"></div>').appendTo(filter_group);

        const field = frappe.ui.form.make_control({
            df: filter,
            parent: col,
            render_input: true
        });

        field.refresh();

        if (filter.default) field.set_value(filter.default);

        page[filter.fieldname] = field;

        field.df.onchange = () => {
            page.body.find('.result-container-ret').remove();
            page.body.find('#download_btn_group_ret').remove();
        };
    });

    // Auto-set permitted company

    let permitted = frappe.defaults.get_user_permissions();
    const company = permitted.Company && permitted.Company.length
        ? permitted.Company[0].doc
        : null;

    if (page.company) page.company.set_value(company);

    // ---------------- Buttons ----------------

    $(`
        <div class="form-group row">
            <div class="col-sm-12 d-flex justify-content-end">
                <button class="btn btn-outline-danger mr-2" id="clear_btn_ret">Clear</button>
                <button class="btn btn-primary px-5" id="search_btn_ret">Search</button>
            </div>
        </div>
    `).appendTo(page.body);

    $("#search_btn_ret").on("click", () => {

        if (!page.company.get_value()) {
            frappe.msgprint("Please select Organization");
            return;
        }

        page.current_page = 1;

        search_retirement_cases(gather_filters(page), page);
    });

    $("#clear_btn_ret").on("click", () => {
        search_filters.forEach(f => page[f.fieldname].set_value(''));
        page.body.find('.result-container-ret').remove();
    });

    // ---------------- Helper Functions ----------------

    function gather_filters(page) {
        const filters = {};
        search_filters.forEach(f => filters[f.fieldname] = page[f.fieldname].get_value());
        return filters;
    }

    function search_retirement_cases(filters, page) {

        page.body.find(".result-container-ret").remove();
        page.body.find('#download_btn_group_ret').remove();

        frappe.call({
            method: "nit_hrms.nit_hrms.page.hrms_retirement_appr.hrms_retirement_appr.get_retirement_cases",
            args: { ...filters, page: page.current_page, page_size: page.page_size },
            freeze: true,
            freeze_message: "Searching...",
            callback: function(r) {

                if (!r.message || !r.message.results.length) {
                    frappe.msgprint("No data found");
                    return;
                }

                page.total_results = r.message.total_results;

                // Export Button

                $(`
                    <div class="text-right mb-2" id="download_btn_group_ret">
                        <button class="btn btn-success btn-sm" id="export_ret_excel">
                            <i class="fa fa-file-excel-o"></i> Export to Excel
                        </button>
                    </div>
                `).appendTo(page.body);

                $("#export_ret_excel").on("click", () => {

                    const api = '/api/method/nit_hrms.nit_hrms.page.hrms_retirement_appr.hrms_retirement_appr.get_retirement_cases';

                    open_url_post(api, {
                        export_to_excel: true,
                        ...filters
                    });
                });

                render_table(r.message.results, page);
            }
        });
    }

    function render_table(results, page) {

        const container = $('<div class="result-container-ret"></div>').appendTo(page.body);

        const columns = [

            { id: 'name', name: 'Retirement Case ID', width: 220 },
            { id: 'employee_id', name: 'Employee ID', width: 150 },
            { id: 'employee_name', name: 'Employee Name', width: 200 },
            { id: 'department', name: 'Department', width: 200 },
            { id: 'retirement_date', name: 'Retirement Date', width: 160 },
            { id: 'workflow_state', name: 'Status', width: 160 },

            {
                id: 'actions',
                name: 'Actions',
                width: 120,
                format: (v, r, c, data) =>
                    `<button class="btn btn-primary btn-sm view-ret" data-name="${data.name}">
                        View
                    </button>`
            }
        ];

        new frappe.DataTable(container[0], {
            columns: columns,
            data: results,
            serialNoColumn: true,
            layout: "fixed"
        });

        container.on("click", ".view-ret", function () {
            frappe.set_route("Form", "HRMS Retirement Case", $(this).data("name"));
        });

        create_pagination(container, page);
    }

    function create_pagination(container, page) {

        const totalPages = Math.ceil(page.total_results / page.page_size);

        const pager = $(`
            <div class="text-center mt-3">
                <button class="btn btn-secondary prev">Previous</button>
                Page ${page.current_page} of ${totalPages}
                <button class="btn btn-secondary next">Next</button>
            </div>
        `).appendTo(container);

        pager.find('.prev').prop('disabled', page.current_page <= 1);
        pager.find('.next').prop('disabled', page.current_page >= totalPages);

        pager.find('.prev').on('click', () => {
            page.current_page--;
            search_retirement_cases(gather_filters(page), page);
        });

        pager.find('.next').on('click', () => {
            page.current_page++;
            search_retirement_cases(gather_filters(page), page);
        });
    }
};