frappe.pages['bulk-additional-sala'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Bulk Additional Salary Upload',
        single_column: true
    });

    const container = $('<div class="mt-4"></div>').appendTo(page.body);


    // -------------------------------------------------
    // Download Template Card UI
    // -------------------------------------------------

    const template_card = $(`
        <div class="card mb-4">
            <div class="card-body">

                <h4 class="mb-2">
                    <i class="fa fa-download text-primary"></i>
                    Download Template
                </h4>

                <p class="text-muted">
                    Step 1: Download the Excel template <br>
                    Step 2: Fill <b>Employee</b> and <b>Amount</b> columns <br>
                    Step 3: Upload the filled file below
                </p>

                <button class="btn btn-primary template-btn">
                    <i class="fa fa-file-excel-o"></i>
                    Download Excel Template
                </button>

            </div>
        </div>
    `).appendTo(container);


    template_card.find(".template-btn").on("click", () => {

        window.open(
            "/api/method/nit_hrms.nit_hrms.page.bulk_additional_sala.bulk_additional_sala.download_template"
        );

    });

    // -------------------------------------------------
    // Upload Section
    // -------------------------------------------------

    const upload_section = $(`
        <div class="card">
            <div class="card-body">
                <h4 class="mb-3">
                    <i class="fa fa-upload text-success"></i>
                    Upload Filled Excel
                </h4>
            </div>
        </div>
    `).appendTo(container);

    const upload_container = $('<div class="mt-3"></div>').appendTo(upload_section.find(".card-body"));


    // -------------------------------------------------
    // Filters
    // -------------------------------------------------

    const fields = [

        {
            fieldname: "company",
            label: "Company",
            fieldtype: "Link",
            options: "Company",
            reqd: 1
        },

        {
            fieldname: "payroll_date",
            label: "Payroll Date",
            fieldtype: "Date",
            reqd: 1
        },

        {
            fieldname: "salary_component",
            label: "Salary Component",
            fieldtype: "Link",
            options: "Salary Component",
            reqd: 1
        },

        {
            fieldname: "file",
            label: "Upload Excel",
            fieldtype: "Attach",
            reqd: 1
        }

    ];

    const controls = {};

    fields.forEach(f => {

        let field = frappe.ui.form.make_control({
            df: f,
            parent: upload_container,
            render_input: true
        });

        field.refresh();
        controls[f.fieldname] = field;

    });



    // -------------------------------------------------
    // Upload Button
    // -------------------------------------------------

    const upload_btn = $(`
        <div class="mt-4">
            <button class="btn btn-primary upload-btn">
                Upload Data
            </button>
        </div>
    `).appendTo(upload_container);



    upload_btn.find(".upload-btn").on("click", () => {

        if (!controls.company.get_value()) {
            frappe.msgprint("Please select Company");
            return;
        }

        if (!controls.payroll_date.get_value()) {
            frappe.msgprint("Please select Payroll Date");
            return;
        }

        if (!controls.salary_component.get_value()) {
            frappe.msgprint("Please select Salary Component");
            return;
        }

        if (!controls.file.get_value()) {
            frappe.msgprint("Please upload Excel file");
            return;
        }

        frappe.call({

            method: "nit_hrms.nit_hrms.page.bulk_additional_sala.bulk_additional_sala.upload_additional_salary",

            args: {
                company: controls.company.get_value(),
                payroll_date: controls.payroll_date.get_value(),
                salary_component: controls.salary_component.get_value(),
                file_url: controls.file.get_value()
            },

            freeze: true,
            freeze_message: "Uploading Additional Salary...",

            callback: function(r) {

                if (!r.message) return;

                frappe.msgprint({
                    title: "Upload Complete",
                    message: `Created ${r.message.created_records} records`,
                    indicator: "green"
                });

                if (r.message.errors && r.message.errors.length) {

                    frappe.msgprint({
                        title: "Errors",
                        message: r.message.errors.join("<br>")
                    });

                }
            }

        });

    });

};