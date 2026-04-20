import frappe
from frappe.model.document import Document
from frappe.utils import today, getdate


class HRMSPensioner(Document):

    def validate(self):

        today_date = getdate(today())

        # =====================================
        # CASE 1 — DECEASED → FAMILY PENSION
        # =====================================

        if self.status == "Deceased":

            self.current_pension = self.family_pension or 0
            self.monthly_commutation_recovery = 0
            self.additional_pension = 0

        else:

            # =====================================
            # ACTIVE PENSIONER
            # =====================================

            if self.recovery_end_date and today_date > getdate(self.recovery_end_date):
                self.current_pension = self.basic_pension
            else:
                self.current_pension = self.reduced_pension


            if self.date_of_birth:

                age = today_date.year - getdate(self.date_of_birth).year

                rule = frappe.db.sql("""
                    SELECT percentage
                    FROM `tabHRMS Additional Pension Rule`
                    WHERE %s BETWEEN from_age AND to_age
                    LIMIT 1
                """, (age,), as_dict=True)

                if rule:
                    self.additional_pension = (
                        self.current_pension *
                        rule[0]["percentage"] / 100
                    )
                else:
                    self.additional_pension = 0
            else:
                self.additional_pension = 0

        # =====================================
        # FETCH DA RATE
        # =====================================

        da = frappe.db.sql("""
            SELECT da_percent
            FROM `tabHRMS DA Master`
            WHERE effective_date <= CURDATE()
            ORDER BY effective_date DESC
            LIMIT 1
        """, as_dict=True)

        if da:
            self.da_percent = da[0]["da_percent"]
            self.da_amount = self.current_pension * self.da_percent / 100
        else:
            self.da_percent = 0
            self.da_amount = 0

        # =====================================
        # GROSS PENSION
        # =====================================

        self.gross_pension = (
            self.current_pension +
            self.da_amount +
            (self.additional_pension or 0)
        )

        self.sync_employee()

    # =====================================
    # SYNC TO EMPLOYEE
    # =====================================

    def sync_employee(self):

        if not self.employee:
            return

        frappe.db.set_value(
            "Employee",
            self.employee,
            {
                "custom_current_pension": self.current_pension or 0,
                "custom_family_pension": self.family_pension or 0,
                "custom_additional_pension": self.additional_pension or 0,
                "custom_da_percent": self.da_percent or 0,
                "custom_monthly_commutation_recovery": (
                    self.monthly_commutation_recovery or 0
                ),
                "custom_pension_status": self.status,
                "custom_recovery_end_date": self.recovery_end_date,
                "custom_ppo_number" : self.ppo_number,
                "custom_retirement_date" : self.date_of_retirement,
            }
        )