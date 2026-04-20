
frappe.pages['hrms-performance-app'].on_page_load = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'HRMS Performance Appraisal Approval',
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
		{ fieldname: "appraisal_year", label: (__("Appraisal Year")), fieldtype: 'Link', options: "Fiscal Year",reqd : "true"},
        { fieldname: "department", label: __("Department"), fieldtype: 'Link', options: "Department"},
		{ fieldname: "employee_id", label: __("Employee"), fieldtype: 'Link', options: "Employee"},
		{ fieldname: "employee_grade", label: __("Employee Grade"), fieldtype: 'Link', options: "Employee Grade"},
		{ fieldname: "status", label: __("Status"), fieldtype: 'Select', options: ["Draft","Pending At Employee","Pending At Reporting Officer","Pending At Reviewing Officer","Completed"]},
    ];

    const filter_group = $('<div class="row"></div>').appendTo(page.body);
    search_filters.forEach((filter) => {
        const field_wrapper = $('<div class="col-md-3"></div>').appendTo(filter_group);
        const field = frappe.ui.form.make_control({
            df: filter,
            parent: field_wrapper,
            render_input: true,
        });
        page[filter.fieldname] = field;
		field.df.onchange = () => {
			page.body.find('.result-container-hrms-par').remove();
            page.body.find('#download_btn_group_hrms_par').remove();
		};
		
    });

    const button_group = $(`
        <div class="form-group row">
            <div class="col-sm-12 d-flex justify-content-end">
                <button class="btn btn-outline-danger border border-danger clear-btn-vc-dur btn-md mr-2" id="clear_btn_hrms_par">${__('Clear')}</button>
                <button class="btn btn-primary search-btn-vc-dur btn-md px-5" id="search_btn_hrms_par">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);
    
    $("#search_btn_hrms_par").on("click", function () {
        if (!validate_filters_hrms_par(page)) return;
        const filters = gather_filters_hrms_par(page);
        page.current_page = 1;
        search_transaction_receipt_hrms_par(filters,page);
        page.body.find('#download_btn_group_hrms_par').remove();

    });
    
    $('#clear_btn_hrms_par').on('click', function () {
        clear_filters_hrms_par(page);
    });
    
    function validate_filters_hrms_par(page) {
        const appraisal_year = page.appraisal_year.get_value();
		if (!appraisal_year) {
			frappe.msgprint({ 
				title: __('Appraisal Year'), 
				indicator: 'red', 
				message: __('Please select Appraisal Year before searching.') 
			});
			return false;
		}
        return true;
    }
    
    function gather_filters_hrms_par(page) {
        const filters = {};
        search_filters.forEach(filter => {
            filters[filter.fieldname] = page[filter.fieldname].get_value();
        });
        return filters;
    }
    function clear_filters_hrms_par(page) {
        page.body.find('.result-container-hrms-par').remove();
        search_filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    }
    function search_transaction_receipt_hrms_par(filters, page) {
        page.body.find(".result-container-hrms-par").remove();
        page.body.find('#download_btn_group_hrms_par').remove();
        frappe.call({
            method: "nit_hrms.nit_hrms.page.hrms_performance_app.hrms_performance_app.get_appraisal_details",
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
                    $(`<div class="form-group row" id="download_btn_group_hrms_par" style="margin-bottom: 10px;">
                        <div class="col-sm-12 text-right">
                            <button class="btn btn-sm" style="background-color: green; border-color: green; #006400; color: white; margin-right: 10px;" id="download_excel_btn_hrms_par">
                                <i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Export to Excel')}
                            </button>
                        </div>
                    </div>`).appendTo(page.body);                

                    $('#download_excel_btn_hrms_par').on('click', function () {
                        const filters = gather_filters_hrms_par(page);
                        const api_url = '/api/method/nit_hrms.nit_hrms.page.hrms_performance_app.hrms_performance_app.get_appraisal_details';
                        const data = {
                            export_to_excel: true,
                            ...filters
                        };
                        open_url_post(api_url, data);
                    });
                    
                    transaction_number_details_hrms_par(r.message.results, page);
                    update_pagination_hrms_par(page);
                } else {
                    display_no_results_message_hrms_par(page);
                }
            }
        });
    }

    function transaction_number_details_hrms_par(results, page) {
        if (!results || results.length === 0) {
            display_no_results_message_hrms_par(page);
            return;
        }
        const result_container_hrms_par = $('<div class="result-container-hrms-par"></div>').appendTo(page.body);
        $(`<h4 class="form-section-heading-hrms-par">${__('Performance Appraisal Details')}</h4>`).appendTo(result_container_hrms_par);

        const columns = [
            { id: 'name', name: __('Appraisal ID'), width: 150, editable: false },
			{ id: 'employee_id', name: __('Employee ID'), width: 130, editable: false },
            { id: 'employee_name', name: __('Employee Name'), width: 130, editable: false },
            { id: 'department', name: __('Department'), width: 140, editable: false },
            { id: 'employee_grade', name: __('Employee Grade'), width: 130, editable: false },
            { id: 'workflow_state', name: __('Status'), width: 130, editable: false },

			{ id: 'workflow_state', name: __('Status'), width: 170, editable: false },
			{
                id: 'actions',
                name: __('Actions'),
                width: 110,
                editable: false,
                format: (value, row, column, data) => {
                    return `<button class="btn btn-primary btn-sm view-details" data-ts-note="${data.name}">
                        ${__('View Details')}
                    </button>`;
                },
            },
        ];
        results = results.map(result => ({
            ...result,
        }));
        page.data_for_table = results;
    
        const datatable = new frappe.DataTable(result_container_hrms_par[0], {
            columns: columns,
            data: results,
            serialNoColumn: true,
            layout: 'fixed',
            checkboxColumn: false,
            noDataMessage: __('No Appraisal Record Found'),
        });

        $(result_container_hrms_par).find('.dt-cell__content').css({ 'text-align': 'center' });
		$(result_container_hrms_par).on('click', '.view-details', function () {
			const cont_name = $(this).data('ts-note');
			if (cont_name) {
				frappe.set_route("Form", "Performance Appraisal Report", cont_name);
			}
		});
        create_pagination_controls_hrms_par(result_container_hrms_par, page);
    }

    function create_pagination_controls_hrms_par(container, page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const pagination = $(`
            <div class="text-center pagination-controls-hrms-par">
                <button id="prev_btn_hrms_par" class="btn btn-secondary" ${page.current_page === 1 ? 'disabled' : ''}>${__('Previous')}</button>
                <span> Page ${page.current_page} of ${totalPages} </span>
                <button id="next_btn_hrms_par" class="btn btn-secondary" ${page.current_page === totalPages ? 'disabled' : ''}>${__('Next')}</button>
            </div>
        `).appendTo(container);

        pagination.find('#prev_btn_hrms_par').on('click', () => {
            if (page.current_page > 1) {
                page.current_page--;
                search_transaction_receipt_hrms_par(gather_filters_hrms_par(page), page);
                page.body.find('#download_btn_group_hrms_par').remove();
            }
        });
        pagination.find('#next_btn_hrms_par').on('click', () => {
            if (page.current_page < totalPages) {
                page.current_page++;
                search_transaction_receipt_hrms_par(gather_filters_hrms_par(page), page);
                page.body.find('#download_btn_group_hrms_par').remove();
            }
        });
    }

    function update_pagination_hrms_par(page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const paginationControls = page.body.find('.pagination-controls');
        paginationControls.find('span').text(`Page ${page.current_page} of ${totalPages}`);
        paginationControls.find('#prev_btn_hrms_par').prop('disabled', page.current_page === 1);
        paginationControls.find('#next_btn_hrms_par').prop('disabled', page.current_page === totalPages);
    }

    function display_no_results_message_hrms_par(page) {
        const result_container_hrms_par = $('<div class="result-container-hrms-par"></div>').appendTo(page.body);
        result_container_hrms_par.append(`<p class="text-center">${__('No results found for the given filters.')}</p>`);
        page.body.find('#download_btn_group_hrms_par').remove();
    }
};
