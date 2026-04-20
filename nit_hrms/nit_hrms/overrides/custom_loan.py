import frappe
from frappe.utils import flt
from lending.loan_management.doctype.loan.loan import Loan


class CustomLoan(Loan):

    def calculate_totals(self, on_insert=False):

        # do nothing if already disbursed
        if self.status in ("Disbursed", "Partially Disbursed", "Active"):
            return

        # default behaviour before disbursement
        self.total_payment = 0
        self.total_interest_payable = 0
        self.total_amount_paid = 0

        if not self.is_term_loan:
            self.total_payment = self.loan_amount