import frappe
import oracledb
from frappe.utils import get_datetime, nowdate, add_days
from frappe.model.document import Document


# =========================================================
# DOCTYPE CLASS
# =========================================================
class AttendanceSyncSettings(Document):
    pass


# =========================================================
# ORACLE CONNECTION
# =========================================================
def get_connection(settings):
    host = settings.oracle_host
    port = int(settings.oracle_port or 1521)

    service_name = (settings.get("oracle_service_name") or "").strip()
    sid = (settings.get("oracle_sid") or "").strip()

    if not host:
        frappe.throw("Oracle Host is required")

    if not service_name and not sid:
        frappe.throw("Either Oracle Service Name or SID must be set")

    if service_name:
        dsn = oracledb.makedsn(host, port, service_name=service_name)
    else:
        dsn = oracledb.makedsn(host, port, sid=sid)

    return oracledb.connect(
        user="est",
        password="e",
        dsn=dsn
    )


# =========================================================
# CREATE CHECKIN (UPDATED WITH SHIFT)
# =========================================================
def create_checkin(employee, log_time, log_type, shift):
    frappe.get_doc({
        "doctype": "Employee Checkin",
        "employee": employee,
        "time": get_datetime(log_time),
        "log_type": log_type,
        "shift": shift   
    }).insert(ignore_permissions=True)


# =========================================================
# GET SHIFT
# =========================================================
def get_employee_shift(employee, log_date):
    shift = frappe.db.get_value(
        "Shift Assignment",
        {
            "employee": employee,
            "start_date": ["<=", log_date],
            "end_date": [">=", log_date],
            "docstatus": 1
        },
        "shift_type"
    )

    if not shift:
        shift = frappe.db.get_value(
            "Employee",
            employee,
            "default_shift"
        )

    return shift


# =========================================================
# SINGLE DAY SYNC
# =========================================================
def sync_attendance_for_date(conn, sync_date, late_time):
    cursor = conn.cursor()

    try:
        from datetime import datetime

        oracle_date = datetime.strftime(
            get_datetime(sync_date),
            "%d-%b-%Y"
        ).upper()

        frappe.logger().info(f"[Sync Date] {oracle_date}")

        # CALL PROCEDURE
        cursor.callproc(
            "p_gen_date_attendance",
            [oracle_date, late_time or "09:00", cursor.var(oracledb.CURSOR)]
        )

        # FETCH DATA
        cursor.execute("""
            SELECT 
                A.USERID,
                B.EMPLOYEERFIDNUMBER,
                MIN(A.LOGDATE),
                MAX(A.LOGDATE)
            FROM ESSL_T_DEVICE_LOG@ESSL A
            JOIN EMPLOYEES@ESSL B
                ON A.USERID = B.EMPLOYEECODE
            GROUP BY A.USERID, B.EMPLOYEERFIDNUMBER
        """)

        rows = cursor.fetchall()

        frappe.logger().info(f"Rows fetched: {len(rows)}")

        inserted = 0
        skipped_no_employee = 0
        skipped_no_shift = 0

        for userid, rfid, first_punch, last_punch in rows:

            if not rfid:
                continue

            rfid = str(rfid).strip()

            # EMPLOYEE MAPPING
            employee = frappe.db.get_value(
                "Employee",
                {"employee_number": rfid},
                "name"
            )

            if not employee:
                skipped_no_employee += 1
                frappe.logger().warning(f"No employee for RFID: {rfid}")
                continue

            # SHIFT CHECK
            log_date = None
            if first_punch:
                log_date = get_datetime(first_punch).date()
            elif last_punch:
                log_date = get_datetime(last_punch).date()

            shift = get_employee_shift(employee, log_date)

            if not shift:
                skipped_no_shift += 1
                frappe.logger().warning(
                    f"No shift for {employee} on {log_date}"
                )
                continue

            # IN
            if first_punch:
                first_dt = get_datetime(first_punch)

                if not frappe.db.exists("Employee Checkin", {
                    "employee": employee,
                    "time": first_dt
                }):
                    create_checkin(employee, first_dt, "IN", shift)
                    inserted += 1

            # OUT
            if last_punch and last_punch != first_punch:
                last_dt = get_datetime(last_punch)

                if not frappe.db.exists("Employee Checkin", {
                    "employee": employee,
                    "time": last_dt
                }):
                    create_checkin(employee, last_dt, "OUT", shift)
                    inserted += 1

        frappe.logger().info(
            f"[Inserted] {inserted} | "
            f"[No Employee] {skipped_no_employee} | "
            f"[No Shift] {skipped_no_shift}"
        )

        return inserted

    except Exception as e:
        frappe.log_error(str(e), f"Sync Error {sync_date}")
        raise

    finally:
        cursor.close()


# =========================================================
# MAIN SYNC
# =========================================================
def sync_attendance():
    settings = frappe.get_single("Attendance Sync Settings")

    total_inserted = 0

    start = settings.start_date or add_days(nowdate(), -1)
    end = settings.end_date or nowdate()

    current_date = start

    while current_date <= end:

        conn = None

        try:
            conn = get_connection(settings)

            inserted = sync_attendance_for_date(
                conn,
                current_date,
                settings.late_time
            )

            frappe.db.commit()
            total_inserted += inserted

        except Exception as e:
            frappe.db.rollback()
            frappe.log_error(str(e), f"Error on {current_date}")

        finally:
            if conn:
                try:
                    conn.close()
                except:
                    pass

        current_date = add_days(current_date, 1)

    frappe.logger().info(f"[Total Inserted] {total_inserted}")
    return total_inserted


# =========================================================
# BUTTON
# =========================================================
@frappe.whitelist()
def run_manual_sync():
    inserted = sync_attendance()
    return f"Attendance Sync Completed. Records Inserted: {inserted}"