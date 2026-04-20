frappe.pages['employee-passport-no'].on_page_load = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Employee Passport NOC Approval',
		single_column: true
	});

    page.current_page = 1;
    page.page_size = 20;
    page.total_results = 0;
    page.clear_actions();
    page.clear_menu();
    page.clear_custom_actions();
    $(page.body).addClass("page-layout-main-section");
    const search_filters = [
		{ fieldname: "company", label: __("Organization"), fieldtype: 'Link', options: "Company", reqd: true},
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department"},
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date"},
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date"},
		{ fieldname: "employee_id", label: __("Employee"), fieldtype: "Link", options: "Employee"},



        {fieldname: 'workflow_state', label: __('Employee Passport NOC Status'), fieldtype: 'Select', default: 'All', options: 
            [
                'All','Submitted','Approved','Rejected'
            ]
        },
    ];

    const filter_group = $('<div class="row"></div>').appendTo(page.body);
    search_filters.forEach((filter) => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true,
        });

        field.refresh();
        if (filter.default) {
            field.set_value(filter.default);
        }
        page[filter.fieldname] = field;
		field.df.onchange = () => {
			page.body.find('.result-container-hr-epnoc').remove();
            page.body.find('#download_btn_group_hr_epnoc').remove();
		};
		
    });
    let permitted_org = frappe.defaults.get_user_permissions();
    const company = permitted_org.Company && permitted_org.Company.length > 0 ? permitted_org.Company[0].doc : null;
    if (page.company) {
        page.company.set_value(company);
    }
    const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 d-flex justify-content-end">
                <button class="btn btn-outline-danger border border-danger clear-btn-vc-dur btn-md mr-2" id="clear_btn_hr_epnoc">${__('Clear')}</button>
                <button class="btn btn-primary search-btn-vc-dur btn-md px-5" id="search_btn_hr_epnoc">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);
    
    $("#search_btn_hr_epnoc").on("click", function () {
        if (!validate_filters_hr_epnoc(page)) return;
        const filters = gather_filters_hr_epnoc(page);
        page.current_page = 1;
        search_transaction_receipt_hr_epnoc(filters,page);
        page.body.find('#download_btn_group_hr_epnoc').remove();

    });
    
    $('#clear_btn_hr_epnoc').on('click', function () {
        clear_filters_hr_epnoc(page);
    });
    
    function validate_filters_hr_epnoc(page) {
        const company = page.company.get_value();
        const workflow_state = page.workflow_state.get_value();
		if(!company){
            frappe.msgprint({ 
                title: __('Organization Required'), 
                indicator: 'red', 
                message: __('Please select Organization before searching.') 
            });
            return false;
        }
        
        return true;
    }
    
    function gather_filters_hr_epnoc(page) {
        const filters = {};
        search_filters.forEach(filter => {
            filters[filter.fieldname] = page[filter.fieldname].get_value();
        });
        return filters;
    }
    function clear_filters_hr_epnoc(page) {
        page.body.find('.result-container-hr-epnoc').remove();
        search_filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    }
    function search_transaction_receipt_hr_epnoc(filters, page) {
        page.body.find(".result-container-hr-epnoc").remove();
        page.body.find('#download_btn_group_hr_epnoc').remove();
        frappe.call({
            method: "nit_hrms.nit_hrms.page.employee_passport_no.employee_passport_no.get_passport_noc_request",
			// /home/erpnext/frappe-bench/apps/nit_hrms/nit_hrms/nit_hrms/page.higher_education_app.higher_education_app.py
            args: {...filters, page: page.current_page, page_size: page.page_size },
            
            freeze: true,
            freeze_message: __("Searching..."),
            callback: function (r) {
                if (r.message) {
                    const ts_note = r.message.results;
                    if (!ts_note || ts_note.length === 0) {
                        frappe.msgprint({ title: __('No Data Found'), indicator: 'red', message: __('No details found for the given criteria.') });
                        return;
                    }
                    page.total_results = r.message.total_results;
                    $(`<div class="form-group row" id="download_btn_group_hr_epnoc" style="margin-bottom: 10px;">
                        <div class="col-sm-12 text-right">
                            <button class="btn btn-sm" style="background-color: green; border-color: green; #006400; color: white; margin-right: 10px;" id="download_excel_btn_hr_epnoc">
                                <i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Export to Excel')}
                            </button>
                        </div>
                    </div>`).appendTo(page.body);                

                    $('#download_excel_btn_hr_epnoc').on('click', function () {
                        const filters = gather_filters_hr_epnoc(page);
                        const api_url = '/api/method/nit_hrms.nit_hrms.page.employee_passport_no.employee_passport_no.get_passport_noc_request';
                        const data = {
                            export_to_excel: true,
                            ...filters
                        };
                        open_url_post(api_url, data);
                    });
                    
                    transaction_number_details_hr_epnoc(r.message.results, page);
                    update_pagination_hr_epnoc(page);
                } else {
                    display_no_results_message_hr_epnoc(page);
                }
            }
        });
    }

    function transaction_number_details_hr_epnoc(results, page) {
        if (!results || results.length === 0) {
            display_no_results_message_hr_epnoc(page);
            return;
        }
        const result_container_hr_epnoc = $('<div class="result-container-hr-epnoc"></div>').appendTo(page.body);
        $(`<h4 class="form-section-heading-hr-epnoc">${__('Employee Passport NOC')}</h4>`).appendTo(result_container_hr_epnoc);
        const columns = [
			{ id: 'name', name: __('Employee Passport NOC ID'), width: 280, editable: false },
            { id: 'employee_id', name: __('Employee ID'), width: 100, editable: false },
			{ id: 'employee_name', name: __('Employee Name'), width: 140, editable: false },
			{ id: 'department', name: __('Department'), width: 240, editable: false },
			{ id: 'designation', name: __('Designation'), width: 240, editable: false },
            { id: 'date_of_request', name: __('Date of request'), width: 240, editable: false },
            { id: 'workflow_state', name: __('Status'), width: 180, editable: false },


			{
                id: 'actions',
                name: __('Actions'),
                width: 110,
                editable: false,
                format: (value, row, column, data) => {
                    return `<button class="btn btn-primary btn-sm view-details" data-la-note="${data.name}">
                        ${__('View Details')}
                    </button>`;
                },
            },
        ];
        results = results.map(result => ({
            ...result,
        }));
        page.data_for_table = results;
    
        const datatable = new frappe.DataTable(result_container_hr_epnoc[0], {
            columns: columns,
            data: results,
            serialNoColumn: true,
            layout: 'fixed',
            checkboxColumn: false,
            noDataMessage: __('No Data Found'),
        });

        $(result_container_hr_epnoc).find('.dt-cell__content').css({ 'text-align': 'center' });
		$(result_container_hr_epnoc).on('click', '.view-details', function () {
			const la_name = $(this).data('la-note');
			if (la_name) {
				frappe.set_route("Form", "Employee Passport NOC Request", la_name);
			}
		});
        create_pagination_controls_hr_epnoc(result_container_hr_epnoc, page);
    }

    function create_pagination_controls_hr_epnoc(container, page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const pagination = $(`
            <div class="text-center pagination-controls-hr-epnoc">
                <button id="prev_btn_hr_epnoc" class="btn btn-secondary" ${page.current_page === 1 ? 'disabled' : ''}>${__('Previous')}</button>
                <span> Page ${page.current_page} of ${totalPages} </span>
                <button id="next_btn_hr_epnoc" class="btn btn-secondary" ${page.current_page === totalPages ? 'disabled' : ''}>${__('Next')}</button>
            </div>
        `).appendTo(container);

        pagination.find('#prev_btn_hr_epnoc').on('click', () => {
            if (page.current_page > 1) {
                page.current_page--;
                search_transaction_receipt_hr_epnoc(gather_filters_hr_epnoc(page), page);
                page.body.find('#download_btn_group_hr_epnoc').remove();
            }
        });
        pagination.find('#next_btn_hr_epnoc').on('click', () => {
            if (page.current_page < totalPages) {
                page.current_page++;
                search_transaction_receipt_hr_epnoc(gather_filters_hr_epnoc(page), page);
                page.body.find('#download_btn_group_hr_epnoc').remove();
            }
        });
    }

    function update_pagination_hr_epnoc(page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const paginationControls = page.body.find('.pagination-controls');
        paginationControls.find('span').text(`Page ${page.current_page} of ${totalPages}`);
        paginationControls.find('#prev_btn_hr_epnoc').prop('disabled', page.current_page === 1);
        paginationControls.find('#next_btn_hr_epnoc').prop('disabled', page.current_page === totalPages);
    }

    function display_no_results_message_hr_epnoc(page) {
        const result_container_hr_epnoc = $('<div class="result-container-hr-epnoc"></div>').appendTo(page.body);
        result_container_hr_epnoc.append(`<p class="text-center">${__('No results found for the given filters.')}</p>`);
        page.body.find('#download_btn_group_hr_epnoc').remove();
    }
};
