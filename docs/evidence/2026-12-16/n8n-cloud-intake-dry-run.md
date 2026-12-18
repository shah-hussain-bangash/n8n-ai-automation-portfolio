# n8n Cloud website enquiry intake dry run

On 16 December 2026, a separate unpublished workflow in n8n Cloud completed one manual execution with three synthetic website enquiries. The saved execution shows a successful run in 1.779 seconds. The replacement manual trigger and fixture inputs were built from the repository's [CRM rehearsal workflow](../../../examples/website-enquiry/workflow.json).

| Fixture | Observed result |
| --- | --- |
| Valid name and `example.invalid` email | 1 item reached the accepted branch. |
| Missing email | 1 item reached the rejected branch. |
| Email outside the synthetic domain | 1 item reached the rejected branch. |

## Reproduce the manual test

[Workflow canvas JSON](../../../examples/website-enquiry/n8n-cloud-intake-dry-run.json) · [Step-by-step instructions](../../../examples/website-enquiry/README.md#reproduce-the-n8n-cloud-intake-dry-run)

## Saved execution screenshots

**Accepted** · The valid synthetic enquiry reached the accepted branch.

![n8n execution log showing the valid synthetic enquiry output](n8n-cloud-intake-accepted.jpg)

**Rejected** · The missing email and the email outside the fixture domain reached the rejected branch.

![n8n execution log showing both rejected synthetic enquiries](n8n-cloud-intake-rejected.jpg)

The Odoo lookup, decision, create and update nodes were detached from the manual test route and deactivated. The draft had no public webhook, connected CRM credentials, or messaging nodes. The execution tested intake validation. A browser form, approved test CRM, authenticated reviewer, and external delivery remain pending under the [staging acceptance plan](../../STAGING-ACCEPTANCE.md).

The workspace and execution links are private. The separate [hosted rehearsal archive](website-crm-and-approval.json) records the disposable native Odoo and SMTP checks.

## 18 December rerun

The same unpublished staging draft completed a manual run in **2.245 seconds**. The execution log showed **one accepted and two rejected synthetic enquiries**. The staging canvas still had only a manual trigger, and the Odoo nodes were disconnected, deactivated, and had no assigned credentials. This rerun confirms the intake result. A connected Landbot webhook and independent Odoo record lookup remain unverified.
