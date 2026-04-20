frappe.pages['nit-hr-emp-promote-c'].on_page_load = function(wrapper) {
	$(wrapper).empty();
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Employee Promotion Cycle',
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
		{ fieldname: "promotion_cycle_name", label: __("Promotion Cycle Name"), fieldtype: "Link", options: "NIT Employee Promotion", get_query: function () {
            return {
                filters: {
                    workflow_state: "Approved"
                }
            };
        }},
 
        {fieldname: 'workflow_state', label: __('Promotion Meeting Status'), fieldtype: 'Select', default: 'All', options: 
            [
                'All','Submitted','Approved','Rejected','On Hold','In Progress'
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
			page.body.find('.result-container-hr-epc').remove();
            page.body.find('#download_btn_group_hr_epc').remove();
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
                <button class="btn btn-outline-danger border border-danger clear-btn-vc-dur btn-md mr-2" id="clear_btn_hr_epc">${__('Clear')}</button>
                <button class="btn btn-primary search-btn-vc-dur btn-md px-5" id="search_btn_hr_epc">${__('Search')}</button>
            </div>
        </div>
    `).appendTo(page.body);
    
    $("#search_btn_hr_epc").on("click", function () {
        if (!validate_filters_hr_epc(page)) return;
        const filters = gather_filters_hr_epc(page);
        page.current_page = 1;
        search_transaction_receipt_hr_epc(filters,page);
        page.body.find('#download_btn_group_hr_epc').remove();

    });
    
    $('#clear_btn_hr_epc').on('click', function () {
        clear_filters_hr_epc(page);
    });
    
    function validate_filters_hr_epc(page) {
        const promotion_cycle_name = page.promotion_cycle_name.get_value();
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
    
    function gather_filters_hr_epc(page) {
        const filters = {};
        search_filters.forEach(filter => {
            filters[filter.fieldname] = page[filter.fieldname].get_value();
        });
        return filters;
    }
    function clear_filters_hr_epc(page) {
        page.body.find('.result-container-hr-epc').remove();
        search_filters.forEach(filter => {
            page[filter.fieldname].set_value('');
        });
    }
    function search_transaction_receipt_hr_epc(filters, page) {
        page.body.find(".result-container-hr-epc").remove();
        page.body.find('#download_btn_group_hr_epc').remove();
        frappe.call({
            method: "nit_hrms.nit_hrms.page.nit_hr_emp_promote_c.nit_hr_emp_promote_c.get_employee_promotion",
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
                    $(`<div class="form-group row" id="download_btn_group_hr_epc" style="margin-bottom: 10px;">
                        <div class="col-sm-12 text-right">
                            <button class="btn btn-sm" style="background-color: green; border-color: green; #006400; color: white; margin-right: 10px;" id="download_excel_btn_hr_epc">
                                <i class="fa fa-file-excel-o" aria-hidden="true"></i> ${__('Export to Excel')}
                            </button>
                        </div>
                    </div>`).appendTo(page.body);                

                    $('#download_excel_btn_hr_epc').on('click', function () {
                        const filters = gather_filters_hr_epc(page);
                        const api_url = '/api/method/nit_hrms.nit_hrms.page.nit_hr_emp_promote_c.nit_hr_emp_promote_c.get_employee_promotion';
                        const data = {
                            export_to_excel: true,
                            ...filters
                        };
                        open_url_post(api_url, data);
                    });
                    
                    transaction_number_details_hr_epc(r.message.results, page);
                    update_pagination_hr_epc(page);
                } else {
                    display_no_results_message_hr_epc(page);
                }
            }
        });
    }

    function transaction_number_details_hr_epc(results, page) {
        if (!results || results.length === 0) {
            display_no_results_message_hr_epc(page);
            return;
        }
        const result_container_hr_epc = $('<div class="result-container-hr-epc"></div>').appendTo(page.body);
        $(`<h4 class="form-section-heading-hr-epc">${__('Promotion Cycle Details')}</h4>`).appendTo(result_container_hr_epc);
        const columns = [
			{ id: 'name', name: __('Promotion Cycle'), width: 150, editable: false },
			{ id: 'promotion_cycle_name', name: __('Promotion Cycle Name'), width: 200, editable: false },
            { id: 'promotion_cycle_year', name: __('Year'), width: 100, editable: false },
			{ id: 'effective_date', name: __('Effective Date'), width: 130, editable: false },
			{ id: 'meeting_date', name: __('Meeting Date'), width: 130, editable: false },
			{ id: 'workflow_state', name: __('Status'), width: 230, editable: false },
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
    
        const datatable = new frappe.DataTable(result_container_hr_epc[0], {
            columns: columns,
            data: results,
            serialNoColumn: true,
            layout: 'fixed',
            checkboxColumn: false,
            noDataMessage: __('No Promotion Cycle Found'),
        });

        $(result_container_hr_epc).find('.dt-cell__content').css({ 'text-align': 'center' });
		$(result_container_hr_epc).on('click', '.view-details', function () {
			const la_name = $(this).data('la-note');
			if (la_name) {
				frappe.set_route("Form", "Employee Promotion Cycle", la_name);
			}
		});
        create_pagination_controls_hr_epc(result_container_hr_epc, page);
    }

    function create_pagination_controls_hr_epc(container, page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const pagination = $(`
            <div class="text-center pagination-controls-hr-epc">
                <button id="prev_btn_hr_epc" class="btn btn-secondary" ${page.current_page === 1 ? 'disabled' : ''}>${__('Previous')}</button>
                <span> Page ${page.current_page} of ${totalPages} </span>
                <button id="next_btn_hr_epc" class="btn btn-secondary" ${page.current_page === totalPages ? 'disabled' : ''}>${__('Next')}</button>
            </div>
        `).appendTo(container);

        pagination.find('#prev_btn_hr_epc').on('click', () => {
            if (page.current_page > 1) {
                page.current_page--;
                search_transaction_receipt_hr_epc(gather_filters_hr_epc(page), page);
                page.body.find('#download_btn_group_hr_epc').remove();
            }
        });
        pagination.find('#next_btn_hr_epc').on('click', () => {
            if (page.current_page < totalPages) {
                page.current_page++;
                search_transaction_receipt_hr_epc(gather_filters_hr_epc(page), page);
                page.body.find('#download_btn_group_hr_epc').remove();
            }
        });
    }

    function update_pagination_hr_epc(page) {
        const totalPages = Math.max(1, Math.ceil(page.total_results / page.page_size));
        const paginationControls = page.body.find('.pagination-controls');
        paginationControls.find('span').text(`Page ${page.current_page} of ${totalPages}`);
        paginationControls.find('#prev_btn_hr_epc').prop('disabled', page.current_page === 1);
        paginationControls.find('#next_btn_hr_epc').prop('disabled', page.current_page === totalPages);
    }

    function display_no_results_message_hr_epc(page) {
        const result_container_hr_epc = $('<div class="result-container-hr-epc"></div>').appendTo(page.body);
        result_container_hr_epc.append(`<p class="text-center">${__('No results found for the given filters.')}</p>`);
        page.body.find('#download_btn_group_hr_epc').remove();
    }
};
