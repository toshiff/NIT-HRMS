app_name = "nit_hrms"
app_title = "NIT HRMS"
app_publisher = "VIPL"
app_description = "HRMS module for NIT"
app_email = "tousiff.s@vidarbhainfotech.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "nit_hrms",
# 		"logo": "/assets/nit_hrms/logo.png",
# 		"title": "NIT HRMS",
# 		"route": "/nit_hrms",
# 		"has_permission": "nit_hrms.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/nit_hrms/css/nit_hrms.css"
app_include_js = [
    "/assets/nit_hrms/js/performance_appraisal_dialog.js"
]


# include js, css files in header of web template
# web_include_css = "/assets/nit_hrms/css/nit_hrms.css"
# web_include_js = "/assets/nit_hrms/js/nit_hrms.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "nit_hrms/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
    "Employee": "public/js/employee.js",
    "Leave Application": "public/js/leave_application.js",
    "Salary Slip" : "public/js/salary_slip.js",
    "Salary Structure": "public/js/salary_structure.js",
    "Payroll Entry": "public/js/payroll_entry.js",
    "Salary Structure Assignment": "public/js/salary_structure_assignment.js"

}

# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "nit_hrms/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "nit_hrms.utils.jinja_methods",
# 	"filters": "nit_hrms.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "nit_hrms.install.before_install"
# after_install = "nit_hrms.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "nit_hrms.uninstall.before_uninstall"
# after_uninstall = "nit_hrms.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "nit_hrms.utils.before_app_install"
# after_app_install = "nit_hrms.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "nit_hrms.utils.before_app_uninstall"
# after_app_uninstall = "nit_hrms.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "nit_hrms.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
    "Employee": "nit_hrms.validate.employee.get_employee_permission_query_conditions"
}

#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
    "Loan Repayment Schedule":"nit_hrms.nit_hrms.overrides.loan_repayment_schedule.CustomLoanRepaymentSchedule",
    # "Loan": "nit_hrms.nit_hrms.overrides.custom_loan.CustomLoan",
    # "Loan Disbursement": "nit_hrms.nit_hrms.overrides.custom_loan_disbursement.CustomLoanDisbursement"

}


# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }
doc_events = {
    "Payroll Entry": {
        "validate": "nit_hrms.validate.payroll_entry.validate_salary_structure_assignment"
    },
    "Leave Application": {
        "before_insert": "nit_hrms.validate.leave_application.build_leave_custom_approval_flow",
        "validate": "nit_hrms.validate.leave_application.validate_leave_approval_security",
    },
    "Employee": {
        "after_insert": "nit_hrms.validate.employee.sync_employee_leave_approvers",
        "on_update": [
            "nit_hrms.validate.employee.sync_employee_leave_approvers",
            "nit_hrms.validate.employee.handle_employee_suspension_status_change"
        ],
        "validate": [
            "nit_hrms.validate.employee.calculate_salary_component_amount",
            "nit_hrms.validate.employee.update_salary_structure",
            "nit_hrms.validate.employee.suspension_flag",
            # "nit_hrms.validate.employee.employee_validate"
        ]
    },
    "Leave Approval Rule": {
        "after_insert": "nit_hrms.validate.employee.apply_leave_rule_to_employees",
        "on_update": "nit_hrms.validate.employee.apply_leave_rule_to_employees"
    },
    "Salary Structure":{
        "on_update":"nit_hrms.validate.salary.validate_extra_salary_components"
            },
    "Loan": {
        "on_submit": "nit_hrms.validate.loan.on_submit"
    },

   "Salary Slip": {
        "validate": [
            "nit_hrms.validate.salary.validate_salary_slip_assignment",
            "nit_hrms.validate.salary.handle_multi_assignment_prorated_salary",
            "nit_hrms.validate.salary.backup_salary_assignment_for_suspended_emp",
            "nit_hrms.validate.salary.apply_suspension_deduction_to_base",
            "nit_hrms.validate.salary.restore_hra_amount_after_frappe_calculation"
        ],
        "before_save": [
            "nit_hrms.validate.salary.apply_suspension_deduction_in_before_save",
            "nit_hrms.validate.salary.populate_suspension_info_fields",
            "nit_hrms.validate.salary.fix_hra",
            "nit_hrms.validate.salary.adjust_ssa_from_date_to_month_start"
        ],

        "before_submit": [
            "nit_hrms.validate.salary.ensure_hra_formula_cleared_before_submit"
        ],

        "on_submit": [
            "nit_hrms.validate.salary.on_submit"
        ]
    },
    "Loan Application": {
        "validate": "nit_hrms.validate.loan_application.validate_gpf_application"
    }     

}


# Scheduled Tasks
# ---------------
scheduler_events = {
    "cron": {
        "0 2 31 3 *": [
            "nit_hrms.validate.gpf_intrest.auto_post_interest"
        ],
        "0 1 * * *": [
            "nit_hrms.nit_hrms.doctype.attendance_sync_settings.attendance_sync_settings.sync_attendance"
        ]
    }
}

# scheduler_events = {
# 	"all": [
# 		"nit_hrms.tasks.all"
# 	],
# 	"daily": [
# 		"nit_hrms.tasks.daily"
# 	],
# 	"hourly": [
# 		"nit_hrms.tasks.hourly"
# 	],
# 	"weekly": [
# 		"nit_hrms.tasks.weekly"
# 	],
# 	"monthly": [
# 		"nit_hrms.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "nit_hrms.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "nit_hrms.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "nit_hrms.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["nit_hrms.utils.before_request"]
# after_request = ["nit_hrms.utils.after_request"]

# Job Events
# ----------
# before_job = ["nit_hrms.utils.before_job"]
# after_job = ["nit_hrms.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"nit_hrms.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }


fixtures = [
    {
        "dt": "Workflow",
        "filters": {
            "name": [
                "in",
                [
                    "Employee Promotion",
                    "Promotion Meeting",
                    "Employee Promotion Cycle",
                    "NIT Employee Promotion",
                    "HRMS Promotion Meeting",
                    "HRMS Employee Promotion Cycle",
                    "HRMS Employee Promotion Work Order",
                    "EmployeeLeave Application",
                    "Employee Leave Application",
                    "HRMS Higher Education Workflow",
                    "Employee Passport NOC",
                    "Employee Higher Education Permission",
                    "HRMS Bulk Pay Fixation"
                ],
            ]
        },
    },
    # {
    #     "doctype": "Role",
    #     "filters": [
    #         [
    #             "name",
    #             "in",
    #             [
                 
    #             ],
    #         ]
    #     ],
    # },
    {
        "dt": "Workflow State",    
        "filters": {
            "name": [
                "in",
                [
                   "Forwarded to Establishment Officer",
                   "Forwaded to Executive Officer",
                   "Forwarded to General Manager",
                   "Forwaded to Chairman",
                   "Draft",
                   "Pending At Employee",
                   "Pending At Reporting Officer",
                   "Pending At Reviewing Officer",
                   "Completed",
                   "Pending Approval",
                   "Send To Establishment Department","Send To Assistant Establishment Officer",
                   "On Hold by Establishment Officer",
                   "On Hold Executive Officer"
                ],
            ]
        },
    },
    # {
    #     "dt": "Workflow Action Master",
    #     "filters": {
    #         "name": [
    #             "in",
    #             [
    #                 "Forward to Establishment Officer",
    #                 "Forward to Executive Officer",
    #                 "Forward to General Manager",
    #                 "Forward to Chairman",
    #                 "Send to Employee",
    #                 "Forward to Reporting Office",
    #                 "Forward to Reviewing Officer",
    #                 "Complete Appraisal"
    #             ],
    #         ]
    #     },
    # }
    {
        "doctype": "Custom HTML Block",
        "filters": [
            ["name", "=", "Employee View"]
        ]
    },
    {
        "doctype": "Property Setter",
        "filters": [
            ["name", "in", [
                "Salary Structure-total_earning-allow_on_submit",
                "Salary Structure-total_deduction-allow_on_submit",
                "Salary Structure-net_pay-allow_on_submit",
                "Salary Detail-amount-allow_on_submit",
                # "Salary Detail-condition-allow_on_submit"
            ]]
        ]
    }
]

# =====================================================
# CUSTOM OVERRIDES INITIALIZATION
# =====================================================
import frappe
def override_salary_slip_methods():
	"""Initialize custom method overrides for SalarySlip"""
	try:
		from nit_hrms.validate.salary import override_salary_slip_set_salary_structure_assignment
		override_salary_slip_set_salary_structure_assignment()
	except Exception as e:
		frappe.log_error(f"Failed to initialize custom salary slip overrides: {str(e)}", "NIT HRMS Init")

# Call initialization when app loads
override_salary_slip_methods()
