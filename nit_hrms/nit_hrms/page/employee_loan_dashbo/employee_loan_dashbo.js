frappe.pages['employee-loan-dashbo'].on_page_load = function(wrapper) {

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Loan Details',
        single_column: true
    });

    load_dashboard(page);


    // ================= LOAD DATA =================

    function load_dashboard(page) {
        frappe.call({
            method: "nit_hrms.nit_hrms.page.employee_loan_dashbo.employee_loan_dashbo.get_employee_loans",
            callback: function(r) {
                if (!r.message) return;
                render_dashboard(page, r.message);
            }
        });
    }


    function format_currency(v) {
        return frappe.format(v || 0, {
            fieldtype: "Currency",
            inline: true
        });
    }


    // ================= MAIN UI =================

    function render_dashboard(page, data) {

        const container = $('<div></div>').appendTo(page.body);

        container.append('<h4>My Loans</h4>');


        data.loans.forEach(loan => {

            const schedule = data.schedule.filter(d => d.loan == loan.name);
            const history  = data.demand_history.filter(d => d.loan == loan.name);


            // ===== LOAN CARD =====

            const card = $(`
                <div class="card mb-4 loan-card">

                    <div class="card-header loan-header"
                        style="cursor:pointer; font-weight:600">

                        ▶ ${loan.name}
                        — ${loan.loan_product}
                    </div>

                    <div class="loan-body" style="display:none; padding:18px">
                    </div>

                </div>
            `).appendTo(container);


            const body = card.find(".loan-body");



            body.append(`
                <div class="row mb-3">

                    ${miniCard("Sanctioned", format_currency(loan.loan_amount), "#10B981")}
                    ${miniCard("Disbursed", format_currency(loan.disbursed_amount), "#F59E0B")}

                    ${miniCard("Principal Outstanding", format_currency(loan.principal_outstanding), "#EF4444")}
                    ${miniCard("Interest Due", format_currency(loan.interest_due), "#F59E0B")}
                    ${miniCard("Total Due", format_currency(loan.total_due), "#2563EB")}

                </div>
            `);

            // =====================================================
            // EMI SCHEDULE
            // =====================================================

            body.append(`<h5>EMI Schedule</h5>`);

            const schedule_div = $('<div class="mb-4"></div>')
                .appendTo(body);

            new frappe.DataTable(schedule_div[0], {
                columns: [
                    { name: "Date", id: "payment_date", width: 250 },
                    { name: "Principal", id: "principal_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Interest", id: "interest_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Total", id: "total_payment", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Balance", id: "balance_loan_amount", width: 250,
                        format: v => format_currency(v)
                    }
                ],
                data: schedule,
                serialNoColumn: true,
                layout: "fixed"
            });


            // =====================================================
            // PAID HISTORY
            // =====================================================

            body.append(`<h5>Paid EMI / Demand History</h5>`);

            const history_div = $('<div></div>').appendTo(body);

            new frappe.DataTable(history_div[0], {
                columns: [
                    { name: "Date", id: "demand_date", width: 200 },
                    { name: "Demand", id: "demand_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Paid", id: "paid_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Waived", id: "waived_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Outstanding", id: "outstanding_amount", width: 250,
                        format: v => format_currency(v)
                    },
                    { name: "Type", id: "demand_type", width: 200 }
                ],
                data: history,
                serialNoColumn: true,
                layout: "fixed"
            });

        });


        // ================= ACCORDION BEHAVIOR =================

        container.on("click", ".loan-header", function() {

            const body = $(this).next();

            $(".loan-body").not(body).slideUp();

            $(".loan-header").not(this).each(function() {
                $(this).text($(this).text().replace("▼", "▶"));
            });

            body.slideToggle();

            const isOpen = body.is(":visible");
            const symbol = isOpen ? "▼" : "▶";

            const text = $(this).text().replace("▶", "").replace("▼", "");
            $(this).text(`${symbol} ${text}`);
        });
    }


    // =====================================================
    // SMALL SUMMARY CARD
    // =====================================================

    function miniCard(title, value, color) {
        return `
            <div class="col-md-4 mb-2">
                <div style="
                    background:${color};
                    color:white;
                    border-radius:10px;
                    padding:12px;
                    text-align:center;
                ">
                    <div style="font-size:13px">${title}</div>
                    <div style="font-size:18px;font-weight:600">${value}</div>
                </div>
            </div>
        `;
    }

};