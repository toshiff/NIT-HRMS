import frappe
from frappe.utils import today

def get_latest_da():

    da_list = frappe.get_all(
        "HRMS DA Master",
        filters={"effective_date": ["<=", today()]},
        fields=["da_percent"],
        order_by="effective_date desc",
        limit=1
    )

    if da_list:
        return da_list[0].da_percent

    return 0



@frappe.whitelist()
def update_all_pensioners_da():

    da_percent = get_latest_da()

    if not da_percent:
        frappe.throw("No DA rate found in HRMS DA Master")

    pensioners = frappe.get_all(
        "HRMS Pensioner",
        filters={},  
        fields=["name"]
    )

    updated = 0

    for p in pensioners:

        doc = frappe.get_doc("HRMS Pensioner", p.name)

        # --------------------------------------
        # UPDATE DA
        # --------------------------------------

        doc.da_percent = da_percent
        doc.da_amount = (doc.current_pension or 0) * da_percent / 100

        # --------------------------------------
        # GROSS PENSION
        # --------------------------------------

        doc.gross_pension = (
            (doc.current_pension or 0)
            + (doc.da_amount or 0)
            + (doc.additional_pension or 0)
        )

        doc.save(ignore_permissions=True)

        doc.sync_employee()

        updated += 1

    frappe.db.commit()

    return f"DA updated for {updated} pensioners"