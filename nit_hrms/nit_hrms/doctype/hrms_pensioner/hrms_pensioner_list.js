frappe.listview_settings["HRMS Pensioner"] = {

    onload(listview) {
        setTimeout(() => {

            listview.page.add_inner_button(
                "Update DA for All",

                () => {

                    frappe.confirm(
                        "Update DA for ALL pensioners?",
                        () => {

                            frappe.call({
                                method: "nit_hrms.nit_hrms.api.pension_da_update.update_all_pensioners_da",
                                freeze: true,
                                freeze_message: "Updating DA...",
                                callback(r) {
                                    frappe.msgprint(r.message || "Updated");
                                }
                            });

                        }
                    );

                },

                "Actions"  
            );

        }, 200);
    }
};