// Copyright (c) 2026, NIT and contributors
// For license information, please see license.txt

frappe.ui.form.on("Performance Appraisal Report", {
	refresh(frm) {
		frm.page.clear_indicator();
		$(".actions-btn-group").hide();

		// frm.toggle_display("action", !(frm.is_new() || frm.doc.__unsaved));

		set_disclaimer(frm);
		apply_section_permissions(frm);
		apply_child_column_permissions(frm);
		if (frm.fields_dict.action && frm.fields_dict.action.$input) {
			frm.fields_dict.action.$input.addClass("btn-primary");
		}
	},

	workflow_state(frm) {
		set_disclaimer(frm);
		apply_section_permissions(frm);
		apply_child_column_permissions(frm);

	},

	action(frm) {
		if (frm.is_new() || frm.doc.__unsaved) {
			frappe.msgprint({
				title: __("Save First"),
				indicator: "orange",
				message: __("Please save the document first before taking workflow actions.")
			});
			return;
		}

		nit_hrms.appraisal_dialog.show_appraisal_preview(frm);

	},

	onload(frm) {
		if (frm.is_new()) {
			frm.add_child("details_of_reporting_reviewing_officer");
			frm.add_child("details_leave_list");
			frm.add_child("details_confidential_assessment");
			frm.add_child("details_work_plan");
			frm.add_child("work_completion");
			frm.add_child("personal_attributes");
			frm.add_child("efficiency_wieghtage");
			frm.add_child("domain_recommendation");
			frm.add_child("reviewing_recommendation");
		}
		frm.fields_dict.details_of_reporting_reviewing_officer.grid.get_field("name1").get_query = function(doc) {

            return {
                query: "nit_hrms.nit_hrms.utils.hierarchy.get_higher_designation_employees",
                filters: {
                    employee: doc.employee_id
                }
            };
        };
	},
    after_save(frm) {
        set_disclaimer(frm);
    },


	department(frm) {
		trigger_all_dynamic_lists(frm);
	},

	employee_grade(frm) {
		trigger_all_dynamic_lists(frm);
	},
	populate_officers(frm) {
		if (!frm.doc.department || !frm.doc.employee_grade) return;

		frappe.call({
			method: "nit_hrms.nit_hrms.api.appraisal.get_officer_list",
			args: { department: frm.doc.department, grade: frm.doc.employee_grade },
			callback(res) {
				const officer_list = res.message || [];
				const table_field = "details_of_reporting_reviewing_officer";

				frm.clear_table(table_field);
				officer_list.forEach(off => {
					let row = frm.add_child(table_field);
					row.officer = off;
				});
				frm.refresh_field(table_field);
			}
		});
	},

	leave_details(frm) {
		if (!frm.doc.department || !frm.doc.employee_grade) return;

		frappe.call({
			method: "nit_hrms.nit_hrms.api.appraisal.get_leave_list",
			args: { department: frm.doc.department, grade: frm.doc.employee_grade },
			callback(res) {
				const leave_list = res.message || [];
				const table_field = "details_leave_list";

				frm.clear_table(table_field);
				leave_list.forEach(list => {
					let row = frm.add_child(table_field);
					row.list = list;
				});
				frm.refresh_field(table_field);
			}
		});
	},

	work_completion_details(frm) {
		if (!frm.doc.department || !frm.doc.employee_grade) return;

		frappe.call({
			method: "nit_hrms.nit_hrms.api.appraisal.work_completion_list",
			args: { department: frm.doc.department, grade: frm.doc.employee_grade },
			callback(res) {
				const work_list = res.message || [];
				const table_field = "work_completion";

				frm.clear_table(table_field);
				work_list.forEach(point => {
					let row = frm.add_child(table_field);
					row.points = point;
				});

				frappe.after_ajax(() => frm.refresh_field(table_field));
			}
		});
	},

	personal_attribute_details(frm) {
		if (!frm.doc.department || !frm.doc.employee_grade) return;

		frappe.call({
			method: "nit_hrms.nit_hrms.api.appraisal.personal_attribute_list",
			args: { department: frm.doc.department, grade: frm.doc.employee_grade },
			callback(res) {
				const attribute_list = res.message || [];
				const table_field = "personal_attributes";

				frm.clear_table(table_field);
				attribute_list.forEach(items => {
					let row = frm.add_child(table_field);
					row.items = items;
				});

				frappe.after_ajax(() => frm.refresh_field(table_field));
			}
		});
	},

	efficiency_details(frm) {
		if (!frm.doc.department || !frm.doc.employee_grade) return;

		frappe.call({
			method: "nit_hrms.nit_hrms.api.appraisal.efficiency_list",
			args: { department: frm.doc.department, grade: frm.doc.employee_grade },
			callback(res) {
				const attribute_list = res.message || [];
				const table_field = "efficiency_wieghtage";

				frm.clear_table(table_field);
				attribute_list.forEach(items => {
					let row = frm.add_child(table_field);
					row.items = items;
				});

				frappe.after_ajax(() => frm.refresh_field(table_field));
			}
		});
	}
});

function trigger_all_dynamic_lists(frm) {
	frm.trigger("populate_officers");
	frm.trigger("leave_details");
	frm.trigger("work_completion_details");
	frm.trigger("personal_attribute_details");
	frm.trigger("efficiency_details");
}



function set_disclaimer(frm) {
    const state = frm.doc.workflow_state || "Draft";

    let section_msg = "";
    let section_color = "blue";

    if (frm.is_new() || state === "Draft") {
        section_msg = __("✅ Only <b>Section 1</b> is editable by <b>Establishment Officer</b>. Other sections are view-only.");
        section_color = "orange";
    } else if (state === "Pending At Employee") {
        section_msg = __("✅ Only <b>Self Appraisal</b> section is editable by <b>Employee</b>.");
        section_color = "blue";
    } else if (state === "Pending At Reporting Officer") {
        section_msg = __("✅ Only <b>Section 3</b> is editable by <b>Reporting Officer</b>.");
        section_color = "purple";
    } else if (state === "Pending At Reviewing Officer") {
        section_msg = __("✅ Only <b>Reviewing Officer</b> section is editable now.");
        section_color = "green";
    } else if (state === "Completed") {
        section_msg = __("✅ Document is <b>Completed</b>. All sections are view-only.");
        section_color = "green";
    }

    let next_step_msg = "";
    if (state === "Draft") {
        next_step_msg = __("👉 Next: click <b>Action</b> and <b>Send to Employee</b>.");
    } else if (state === "Pending At Employee") {
        next_step_msg = __("👉 Next: click <b>Action</b> and forward to <b>Reporting Officer</b>.");
    } else if (state === "Pending At Reporting Officer") {
        next_step_msg = __("👉 Next: click <b>Action</b> and forward to <b>Reviewing Officer</b>.");
    } else if (state === "Pending At Reviewing Officer") {
        next_step_msg = __("👉 Next: click <b>Action</b> and <b>Complete</b> the appraisal.");
    } else if (state === "Completed") {
        next_step_msg = __("✅ Workflow Completed.");
    }
    const final_msg = `${section_msg} <br>${next_step_msg}`;

    frm.dashboard.clear_headline();
    if (final_msg) frm.dashboard.set_headline(final_msg, section_color);
}

function apply_section_permissions(frm) {
	const state = frm.doc.workflow_state || "Draft";

	lock_all_fields(frm);

	if (frm.is_new() || state === "Draft") return enable_section_1(frm);
	if (state === "Pending At Employee") return enable_self_appraisal(frm);
	if (state === "Pending At Reporting Officer") return enable_reporting_officer(frm);
	if (state === "Pending At Reviewing Officer") return enable_reviewing_officer(frm);
}

function lock_all_fields(frm) {
	(frm.meta.fields || []).forEach(df => {
		if (!df.fieldname) return;
		if (["Section Break", "Tab Break", "Column Break", "HTML", "Button"].includes(df.fieldtype)) return;
		frm.set_df_property(df.fieldname, "read_only", 1);
	});

	[
		"details_of_reporting_reviewing_officer",
		"details_leave_list",
		"details_confidential_assessment",
		"details_work_plan",
		"work_completion",
		"personal_attributes",
		"efficiency_wieghtage",
		"domain_recommendation",
		"reviewing_recommendation"
	].forEach(t => disable_child_table(frm, t));
}

function unlock_field(frm, fieldname) {
	if (!fieldname) return;
	if (!frm.fields_dict[fieldname]) return;
	frm.set_df_property(fieldname, "read_only", 0);
}

function enable_section_1(frm) {
	[
		"appraisal_report_for_period",
		"employee_id",
		"employee_name",
		"date_of_birth",
		"department",
		"employee_grade",
		"previous_date",
		"from_date",
		"to_date"
	].forEach(f => unlock_field(frm, f));

	enable_child_table(frm, "details_of_reporting_reviewing_officer");
	enable_child_table(frm, "details_leave_list");
	enable_child_table(frm, "details_confidential_assessment");
}

function enable_self_appraisal(frm) {
	[
		"tasks_required_perform",
		"noteworthy_work_done",
		"difficult_targets",
		"near_service_period",
		"long_service_period",
		"annual_work_plan",
		"assest_liability_submitted",
		"date_of_submission"
	].forEach(f => unlock_field(frm, f));

	enable_child_table(frm, "details_work_plan");
}

function enable_reporting_officer(frm) {
	[
		"reporting_officer_agree",
		"reporting_officer_remark",
		"reporting_officer_factual",
		"reporting_officer_skill_up",
		"reporting_manager_remark_disabled",
		"reporting_officer_remark1",
		"overall_gradation"
	].forEach(f => unlock_field(frm, f));

	enable_child_table(frm, "work_completion");
	enable_child_table(frm, "personal_attributes");
	enable_child_table(frm, "efficiency_wieghtage");
	enable_child_table(frm, "domain_recommendation");
}

function enable_reviewing_officer(frm) {
	[
		"review_agreement",
		"reviewing_officer_opinion",
		"reviewing_officer_overall",
		"reviewing_officer_overall1",
		"reviewing_officer_gradation"
	].forEach(f => unlock_field(frm, f));

	enable_child_table(frm, "reviewing_recommendation");
	enable_child_table(frm, "work_completion");
	enable_child_table(frm, "personal_attributes");
	enable_child_table(frm, "efficiency_wieghtage");
}

function disable_child_table(frm, table_fieldname) {
	if (!frm.fields_dict[table_fieldname]) return;

	frm.set_df_property(table_fieldname, "read_only", 1);

	const grid = frm.fields_dict[table_fieldname].grid;
	if (grid) {
		grid.wrapper
			.find(".grid-add-row, .grid-remove-rows, .grid-delete-row, .grid-row-check")
			.hide();
	}
}

function enable_child_table(frm, table_fieldname) {
	if (!frm.fields_dict[table_fieldname]) return;

	frm.set_df_property(table_fieldname, "read_only", 0);

	const grid = frm.fields_dict[table_fieldname].grid;
	if (grid) {
		grid.wrapper
			.find(".grid-add-row, .grid-remove-rows, .grid-delete-row, .grid-row-check")
			.show();
	}
}

function apply_child_column_permissions(frm) {
	const state = frm.doc.workflow_state || "Draft";
	const roles = frappe.user_roles || [];

	const tables = [
		"work_completion",
		"personal_attributes",
		"efficiency_wieghtage"
	];

	frappe.after_ajax(() => {
		setTimeout(() => {
			tables.forEach(t => {
				if (!frm.fields_dict[t] || !frm.fields_dict[t].grid) return;

				const grid = frm.fields_dict[t].grid;

				grid.update_docfield_property("reporting_officer", "read_only", 1);
				grid.update_docfield_property("review_officer", "read_only", 1);

				if (state === "Pending At Reporting Officer" && roles.includes("Reporting Officer")) {
					grid.update_docfield_property("reporting_officer", "read_only", 0);
					grid.update_docfield_property("review_officer", "read_only", 1);
				}

				if (state === "Pending At Reviewing Officer" && roles.includes("Reviewing Officer")) {
					grid.update_docfield_property("review_officer", "read_only", 0);
					grid.update_docfield_property("reporting_officer", "read_only", 1);
				}

				grid.refresh();
				frm.refresh_field(t);
			});
		}, 300);
	});
}




// function show_appraisal_preview(frm) {
// 	const preview_html = $(`<div style="font-size:12px;">${generateAppraisalDetails(frm)}</div>`);

// 	const dialog = new frappe.ui.Dialog({
// 		title: "<b>Performance Appraisal Approval Dialog</b>",
// 		fields: [
// 			{ fieldname: "preview_html", fieldtype: "HTML", options: preview_html },
// 			{ fieldname: "workflow_action_buttons", fieldtype: "HTML" }
// 		],
// 		size: "extra-large"
// 	});

// 	dialog.$wrapper.off("click", ".workflow-action-button");
// 	generate_workflow_action_buttons_appraisal(frm, dialog);
// 	dialog.show();
// }

// function generateAppraisalDetails(frm) {
// 	const detailsFields = [
// 		{ label: "Employee", value: frm.doc.employee_id },
// 		{ label: "Employee Name", value: frm.doc.employee_name },
// 		{ label: "Department", value: frm.doc.department },
// 		{ label: "Grade", value: frm.doc.employee_grade },
// 		{ label: "Date of Birth", value: frm.doc.date_of_birth },
// 		{ label: "Appraisal Report for Period ", value: frm.doc.appraisal_report_for_period },
// 		{ label: "Workflow State", value: frm.doc.workflow_state }
// 	];

// 	return `
// 		${generateInputRows(detailsFields)}
// 		${generateDraftStateAlert(frm)}
// 		${generateRemarksSectionAppraisal()}
// 		${generateAttachmentTableAppraisal(frm)}
// 		<hr>
// 	`;
// }

// function generateInputRows(fields) {
// 	const rowSize = 4;
// 	let rows = "";

// 	for (let i = 0; i < fields.length; i += rowSize) {
// 		rows += '<div class="row">';
// 		for (let j = 0; j < rowSize; j++) {
// 			if (i + j >= fields.length) continue;
// 			const field = fields[i + j];

// 			rows += `
// 				<div class="col-md-3">
// 					<label>${field.label}</label>
// 					<input type="text" class="form-control" style="background:#f3f3f3;"
// 						value="${field.value || ""}" readonly>
// 				</div>`;
// 		}
// 		rows += "</div><br>";
// 	}

// 	return rows;
// }

// function generateDraftStateAlert(frm) {
// 	if (frm.doc.workflow_state !== "Draft") return "";

// 	return `
// 		<div style="margin:10px 0 20px; padding:12px 15px;
// 			border-left:5px solid #f0ad4e; background:#fff8e6;
// 			border-radius:6px; font-size:13px;">
// 			<b style="color:#d58512;">⚠ ${__("Draft State")}:</b>
// 			${__("Please forward to Employee using workflow action")}
// 			<b>${__("Send to Employee")}</b>.
// 		</div>
// 	`;
// }

// function generateRemarksSectionAppraisal() {
// 	return `
// 		<h4 style="margin-top:20px;">
// 			<b>${__("Remarks")} <span style="color:red">*</span></b>
// 		</h4>
// 		<div class="row">
// 			<div class="col-md-12">
// 				<textarea class="form-control current-user-remarks"
// 					style="background:#fff; height:120px;"
// 					placeholder="${__("Enter your remarks here...")}"></textarea>
// 			</div>
// 		</div>
// 		<hr>
// 	`;
// }

// function generateAttachmentTableAppraisal(frm) {
// 	if (frm.is_new()) return "";

// 	const attachments = frm.doc.hrms_approval_workflow_track || [];
// 	let html = `<h4 style="margin-top:20px;"><b>${__("Approval Attachments")}</b></h4>`;

// 	if (!attachments.length) {
// 		return html + `<p style="color:#888;">${__("No attachments added.")}</p><hr>`;
// 	}

// 	html += `
// 		<table class="table table-bordered" style="font-size:12px;">
// 			<thead>
// 				<tr>
// 					<th style="width:30%">${__("Action By")}</th>
// 					<th style="width:30%">${__("Remarks")}</th>
// 					<th style="width:20%">${__("Submission Date & Time")}</th>
// 					<th style="width:20%">${__("Status")}</th>
// 				</tr>
// 			</thead>
// 			<tbody>`;

// 	attachments.forEach(row => {
// 		html += `
// 			<tr>
// 				<td>${row.action_by || ""}</td>
// 				<td>${row.remarks || ""}</td>
// 				<td>${row.submittedcomment_datetime ? frappe.format(row.submittedcomment_datetime, { fieldtype: "Datetime" }) : ""}</td>
// 				<td>${row.verification_type || ""}</td>
// 			</tr>`;
// 	});

// 	html += `</tbody></table><hr>`;
// 	return html;
// }

// function generate_workflow_action_buttons_appraisal(frm, dialog) {
// 	frappe.call({
// 		method: "nit_hrms.nit_hrms.utils.workflow.get_action",
// 		args: { doctype: frm.doc.doctype, docname: frm.doc.name },
// 		callback(res) {
// 			const actions = res?.message || [];

// 			if (!actions.length) {
// 				dialog.fields_dict.workflow_action_buttons.$wrapper.html(`
// 					<div style="text-align:right; color:#888; padding-top:10px;">
// 						${__("No workflow action available for your role/state.")}
// 					</div>
// 				`);
// 				return;
// 			}

// 			const buttons = actions.map(action =>
// 				`<button type="button"
// 					class="workflow-action-button btn btn-primary btn-md mr-2"
// 					data-action="${action}">${__(action)}</button>`
// 			).join("");

// 			dialog.fields_dict.workflow_action_buttons.$wrapper.html(`
// 				<div class="container">
// 					<div class="row">
// 						<div class="col-md-12 d-flex justify-content-end">${buttons}</div>
// 					</div>
// 				</div>
// 			`);

// 			dialog.$wrapper.on("click", ".workflow-action-button", function () {
// 				const action = $(this).data("action");
// 				const remarks = dialog.$wrapper.find(".current-user-remarks").val();

// 				showWorkflowConfirmationDialogAppraisal(frm, dialog, action, remarks);
// 			});
// 		}
// 	});
// }

// function showWorkflowConfirmationDialogAppraisal(frm, parentDialog, action, remarks) {
// 	const confirmDialog = new frappe.ui.Dialog({
// 		title: __("Confirm Action"),
// 		fields: [{
// 			fieldtype: "HTML",
// 			fieldname: "message",
// 			options: `
// 				<div style="text-align:center; font-size:18px; color:#f5740cf8; margin-bottom:20px;">
// 					${__("Do you want to ")} <b>${action}</b> ?
// 				</div>
// 			`
// 		}]
// 	});

// 	confirmDialog.$wrapper.find(".modal-body").append(`
// 		<div style="display:flex; justify-content:center; gap:20px; margin-top:20px;">
// 			<button class="btn btn-secondary btn-no" style="width:150px;">${__("No")}</button>
// 			<button class="btn btn-primary btn-yes" style="width:150px;">${__("Yes")}</button>
// 		</div>
// 	`);

// 	confirmDialog.$wrapper.find(".btn-yes").on("click", async function () {
// 		if (!remarks || remarks.trim() === "") {
// 			frappe.msgprint({
// 				title: __("Missing Remarks"),
// 				indicator: "red",
// 				message: __("Please enter remarks before proceeding.")
// 			});
// 			return;
// 		}

// 		confirmDialog.hide();
// 		await processWorkflowActionAppraisal(frm, parentDialog, action, remarks);
// 	});

// 	confirmDialog.$wrapper.find(".btn-no").on("click", function () {
// 		confirmDialog.hide();
// 	});

// 	confirmDialog.show();
// }

// async function processWorkflowActionAppraisal(frm, dialog, action, remarks) {
// 	try {
// 		// ✅ save any changes first
// 		if (frm.is_dirty()) {
// 			await frm.save();
// 		}

// 		const res = await frappe.call({
// 			method: "nit_hrms.nit_hrms.utils.workflow.update_document_status",
// 			args: {
// 				doctype: frm.doc.doctype,
// 				doc_name: frm.doc.name,
// 				action: action,
// 				attachment: "",
// 				remarks: remarks
// 			}
// 		});

// 		if (!res.exc) {
// 			await frm.reload_doc();

// 			set_disclaimer(frm);
// 			apply_section_permissions(frm);

// 			dialog.hide();
// 			frappe.set_route("List", frm.doc.doctype);
// 		}
// 	} catch (e) {
// 		console.error(e);
// 		frappe.msgprint({
// 			title: __("Error"),
// 			indicator: "red",
// 			message: __("Could not save/apply workflow. Please check mandatory fields.")
// 		});
// 	}
// }


