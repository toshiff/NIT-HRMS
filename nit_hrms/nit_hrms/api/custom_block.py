import frappe
from frappe.utils import today, getdate
from datetime import datetime
from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on


@frappe.whitelist()
def get_dashboard_data():
    user = frappe.session.user

    # 🔹 Get Employee linked to logged-in user
    emp = frappe.db.get_value(
        "Employee",
        {"user_id": user},
        ["name", "employee_name", "designation", "department", "company","employee_number"],
        as_dict=True,
    )

    if not emp:
        return {}

    # ----------------------------
    # 🔹 Attendance Summary (This Month)
    # ----------------------------
    start_date = datetime.today().replace(day=1).date()

    attendance = frappe.db.sql(
        """
        SELECT status, COUNT(*) as count
        FROM `tabAttendance`
        WHERE employee=%s AND attendance_date >= %s
        GROUP BY status
        """,
        (emp.name, start_date),
        as_dict=True,
    )

    att_map = {"Present": 0, "On Leave": 0, "Absent": 0, "total": 0}
    for row in attendance:
        att_map[row.status] = row.count
        att_map["total"] += row.count

    # ----------------------------
    # 🔹 Leave Balance
    # ----------------------------
    leave_allocations = frappe.get_all(
        "Leave Allocation",
        filters={
            "employee": emp.name,
            "docstatus": 1
        },
        fields=[
            "leave_type",
            "total_leaves_allocated",
            "unused_leaves"
        ]
    )

    leaves = {}

    for la in leave_allocations:
        balance = get_leave_balance_on(
            employee=emp.name,
            leave_type=la.leave_type,
            date=today()
        )

        total = float(la.total_leaves_allocated or 0)
        remaining = float(balance or 0)
        taken = total - remaining

        leaves[la.leave_type] = {
            "total": total,
            "taken": taken,
            "remaining": remaining
        }



    # ----------------------------
    # 🔹 Next Holiday
    # ----------------------------
    holiday = frappe.db.sql(
        """
        SELECT description, holiday_date
        FROM `tabHoliday`
        WHERE holiday_date >= %s
        ORDER BY holiday_date ASC
        LIMIT 1
        """,
        today(),
        as_dict=True,
    )


    # ----------------------------
    # 🔹 Final Response
    # ----------------------------
    return {
        "employee": emp,
        "designation": emp.designation,
        "department": emp.department,
        "attendance": att_map,
        "leaves": {"leave_allocation": leaves},
        "next_holiday": [
            {
                "description": holiday[0].description,
                "formatted_date": holiday[0].holiday_date.strftime("%d-%b-%Y"),
            }
        ]
        if holiday
        else []    }
