import frappe
from frappe.utils import flt
from lending.loan_management.doctype.loan_repayment_schedule.loan_repayment_schedule import LoanRepaymentSchedule


class CustomLoanRepaymentSchedule(LoanRepaymentSchedule):

    def make_repayment_schedule(
        self,
        schedule_field,
        previous_interest_amount,
        balance_amount,
        additional_principal_amount,
        pending_prev_days,
        rate_of_interest,
        principal_share_percentage,
        interest_share_percentage,
        partner_schedule_type=None,
    ):

        loan = frappe.get_doc("Loan", self.loan)

        phase_order = loan.get("custom_repayment_phase_order")
        interest_months = loan.get("custom_interest_phase_months") or 0
        principal_months = loan.get("custom_principal_phase_months") or 0

        loan_amount = flt(loan.loan_amount)

        payment_date = self.repayment_start_date

        # -----------------------------
        # DEFAULT ERPNext BEHAVIOR
        # -----------------------------

        if phase_order in (None, "", "Normal EMI"):

            return super().make_repayment_schedule(
                schedule_field,
                previous_interest_amount,
                balance_amount,
                additional_principal_amount,
                pending_prev_days,
                rate_of_interest,
                principal_share_percentage,
                interest_share_percentage,
                partner_schedule_type,
            )

        # -----------------------------
        # PRINCIPAL FIRST (NIT RULE)
        # -----------------------------

        if phase_order == "Principal First":

            balance = loan_amount

            principal_emi = int(loan_amount / principal_months)
            principal_remainder = loan_amount - (principal_emi * principal_months)

            total_interest = 0

            # -----------------------------
            # PRINCIPAL PHASE
            # -----------------------------

            for i in range(principal_months):

                if i == 0:
                    principal = principal_emi + principal_remainder
                    principal = round(principal)
                else:
                    principal = int(principal_emi)

                balance -= principal

                if balance > 0:
                    interest = flt(balance * rate_of_interest / 1200, 2)
                    total_interest += interest

                self.add_repayment_schedule_row(
                    payment_date,
                    principal,
                    0,
                    principal,
                    balance,
                    30,
                    repayment_schedule_field=schedule_field,
                )

                payment_date = self.get_next_payment_date(payment_date)

            # -----------------------------
            # INTEREST EMI
            # -----------------------------

            interest_emi = int(total_interest / interest_months)
            interest_remainder = total_interest - (interest_emi * interest_months)

            # -----------------------------
            # INTEREST PHASE
            # -----------------------------

            for i in range(interest_months):

                if i == 0:
                    interest_amount = interest_emi + interest_remainder
                    interest_amount = round(interest_amount)
                else:
                    interest_amount = int(interest_emi)

                self.add_repayment_schedule_row(
                    payment_date,
                    0,
                    interest_amount,
                    interest_amount,
                    balance,
                    30,
                    repayment_schedule_field=schedule_field,
                )

                payment_date = self.get_next_payment_date(payment_date)

            return