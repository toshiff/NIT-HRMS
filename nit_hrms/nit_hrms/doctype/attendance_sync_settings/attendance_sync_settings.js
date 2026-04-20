// Copyright (c) 2026, VIPL and contributors
// For license information, please see license.txt

frappe.ui.form.on('Attendance Sync Settings', {
    refresh: function(frm) {
        frm.add_custom_button('Sync Attendance Now', function() {
            frappe.call({
                method: 'nit_hrms.nit_hrms.doctype.attendance_sync_settings.attendance_sync_settings.run_manual_sync',
                callback: function(r) {
                    frappe.msgprint("Attendance Sync Completed");
                }
            });
        });
    }
});
