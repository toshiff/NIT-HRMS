import frappe
from frappe.model.document import Document
from frappe.utils import getdate, add_years
from dateutil.relativedelta import relativedelta


class HRMSRetirementCase(Document):

    # =====================================
    # VALIDATE
    # =====================================

    def validate(self):
        self.calculate_service()
        self.calculate_qs()

    # =====================================
    # SERVICE PERIOD
    # =====================================

    def calculate_service(self):

        if not self.date_of_joining or not self.retirement_date:
            return

        doj = getdate(self.date_of_joining)
        dor = getdate(self.retirement_date)

        diff = relativedelta(dor, doj)

        self.service_years = diff.years
        self.service_months = diff.months
        self.service_days = diff.days

    # =====================================
    # QUALIFYING SERVICE
    # =====================================

    def calculate_qs(self):

        rule = frappe.get_single("HRMS Pension Rule Master")

        years = self.service_years - (self.non_qualifying_years or 0)

        # Half-year rounding rule (configurable)
        if rule.half_year_rounding and self.service_months >= 6:
            years += 1

        # QS cap
        if rule.max_qs_years:
            years = min(years, rule.max_qs_years)

        self.qs_years = years
        self.qs_month = self.service_months
        self.qs_days = self.service_days

    # =====================================
    # MAIN PENSION CALCULATION
    # =====================================

    def calculate_pension(self):

        rule = frappe.get_single("HRMS Pension Rule Master")

        # ---- Average Pay ----
        if not self.pay_details:
            frappe.throw("Enter last 10 months pay")

        total = sum(d.basic_pay for d in self.pay_details)
        avg = total / len(self.pay_details)

        self.avg_pay_10 = avg

        pension_avg = avg * rule.basic_percent / 100
        pension_last = self.last_basic_pay * rule.basic_percent / 100

        basic = max(pension_avg, pension_last)

        self.pension_avg_pay = pension_avg
        self.pension_last_pay = pension_last
        self.basic_pension = basic

        # ---- Family Pension ----
        self.family_pension = basic * rule.family_percent / 100

        # ---- Reduced Pension ----
        comm = self.commutation_percent or 0

        if comm > rule.max_commutation:
            frappe.throw("Commutation exceeds allowed limit")

        self.reduced_pension = basic * (1 - comm / 100)

        # ---- Commutation Value ----
        self.commutation_value = (
            basic *
            comm / 100 *
            12 *
            rule.comm_factor
        )

        # ---- Gratuity ----
        if self.gratuity_applicable:

            gratuity = (
                self.last_basic_pay *
                self.qs_years *
                rule.gratuity_multiplier
            )

            # Apply ceiling
            if rule.gratuity_ceiling:
                gratuity = min(gratuity, rule.gratuity_ceiling)

            self.gratuity_amount = gratuity

        # ---- Recoveries ----
        self.total_recovery = sum(r.amount for r in self.recoveries)

        # ---- Net Payable ----
        self.net_payable = (
            self.gratuity_amount +
            self.commutation_value -
            self.total_recovery
        )

    # =====================================
    # ON SUBMIT → CREATE PENSIONER
    # =====================================

    def on_submit(self):

        rule = frappe.get_single("HRMS Pension Rule Master")

        recovery_years = rule.recovery_years or 0
        monthly_recovery = 0

        if recovery_years > 0:
            monthly_recovery = (
                self.commutation_value /
                (recovery_years * 12)
            )

        recovery_end_date = add_years(
            self.retirement_date,
            recovery_years
        ) if recovery_years else None

        # ---- Create Pensioner ----
        pen = frappe.new_doc("HRMS Pensioner")

        pen.employee = self.employee_id
        pen.date_of_retirement = self.retirement_date
        pen.ppo_number = self.ppo_number
        pen.status = "Active"
        pen.designation = self.designation
        pen.department = self.department

        pen.basic_pension = self.basic_pension
        pen.reduced_pension = self.reduced_pension
        pen.family_pension = self.family_pension
        pen.gratuity_amount = self.gratuity_amount

        pen.bank_name = self.bank_name
        pen.branch = self.branch
        pen.account_number = self.account_number

        # ---- Commutation ----
        pen.commutation_percent = self.commutation_percent
        pen.commutation_value = self.commutation_value
        pen.monthly_commutation_recovery = monthly_recovery
        pen.commutation_date = self.retirement_date
        pen.recovery_years = recovery_years
        pen.recovery_end_date = recovery_end_date

        # Initial pension
        pen.current_pension = self.reduced_pension

        pen.insert(ignore_permissions=True)

        # ---- Update Employee ----
        emp = frappe.get_doc("Employee", self.employee_id)

        emp.custom_is_pensioner = 1
        emp.custom_ppo_number = self.ppo_number
        emp.custom_basic_pension = self.basic_pension
        emp.custom_reduced_pension = self.reduced_pension
        emp.custom_family_pension = self.family_pension

        emp.save(ignore_permissions=True)


# =====================================
# BUTTON: Calculate Pension
# =====================================

@frappe.whitelist()
def calculate_retirement_case(docname):

    doc = frappe.get_doc("HRMS Retirement Case", docname)

    if doc.docstatus != 0:
        frappe.throw("Cannot calculate after submission")

    doc.calculate_pension()
    doc.save()