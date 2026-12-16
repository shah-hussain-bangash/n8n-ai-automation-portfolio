# Lead Management, Outreach and Reporting

Google Sheets lead intake, AI scoring and drafting, Slack approval, email/WhatsApp outreach, audit rows and an ElevenLabs/Twilio call branch.

**Status:** Inactive by default. The webhook outreach branch passed nine isolated scenarios in n8n 2.50.6 with simulated integrations.

## Architecture

Entry points: `Lead Webhook (HTTP)`, `New Lead Found`

Integrations: Google Sheets, OpenAI, Slack, Brevo, WhatsApp Business, ElevenLabs / Twilio, MySQL.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below. Run a connected rehearsal with test recipients, confirm provider receipts and inspect the resulting lead and audit rows before activation.

## Review before activation

- Configure the approved WhatsApp template and its parameter mapping in `Send WhatsApp`. The export uses the sample `hello_world|en_US` template.
- The `Email Sent` and `WhatsApp Sent` fields record acceptance of the submission by each provider. Verify delivery separately using provider delivery events.

- The source filename mentions Power BI, but this export contains no configured Power BI destination. Its MySQL node has no query. Reporting integration remains to be completed.
- Check Response Status is configured as appendOrUpdate, not a read. Review this before relying on response detection.
- The webhook and spreadsheet call branches use different payload shapes and field casing. Test both separately.
- Repeat Until Response / Stop is a noOp node, not an implemented stop policy. Define suppression, retry limits and stop conditions.

## Validation

The corrected webhook outreach branch passed **9 of 9** local scenarios. The original export passed **1 of 9** on the same checks. The workflow requires boolean approval and a complete draft, logs each channel's receipt separately, and preserves the prior lead status when both submissions fail. Existing leads are updated by their existing `Lead ID`.

![Nine isolated n8n execution results for lead management and outreach](../../docs/images/execution-evidence/lead-outreach-reporting.png)

[Open the execution evidence](../../docs/evidence/2026-12-15/lead-outreach-reporting.json) or [view structural validation](validation.json). The tests used synthetic leads and simulated services. Calling, follow-up, Power BI, and live provider delivery are outside the verified scope. The inactive export contains 50 nodes and 52 connections.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Lead Webhook (HTTP) | `n8n-nodes-base.webhook` | default |
| Validate Required Fields | `n8n-nodes-base.if` | default |
| Send Error Alert (Slack) | `n8n-nodes-base.slack` | default |
| Search Existing Lead | `n8n-nodes-base.googleSheets` | default |
| Duplicate Found? | `n8n-nodes-base.if` | default |
| Update Existing Lead | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Create New Lead | `n8n-nodes-base.googleSheets` | append |
| AI Classify & Score Lead | `@n8n/n8n-nodes-langchain.openAi` | default |
| AI Generate Draft | `@n8n/n8n-nodes-langchain.openAi` | default |
| Parse AI Draft | `n8n-nodes-base.code` | default |
| Post Lead Summary (Slack) | `n8n-nodes-base.slack` | default |
| Sales Manager Approval | `n8n-nodes-base.slack` | sendAndWait |
| Approved? | `n8n-nodes-base.if` | default |
| Return to Sales Team (Slack) | `n8n-nodes-base.slack` | default |
| Notify Sales Team (Rejected) | `n8n-nodes-base.slack` | default |
| Assign Lead | `n8n-nodes-base.set` | default |
| Send Email (Brevo) | `n8n-nodes-base.sendInBlue` | default |
| Merge Comms | `n8n-nodes-base.merge` | default |
| Send WhatsApp | `n8n-nodes-base.whatsApp` | default |
| Record Email Receipt | `n8n-nodes-base.code` | default |
| Record WhatsApp Receipt | `n8n-nodes-base.code` | default |
| Track Delivery Status | `n8n-nodes-base.code` | default |
| Update Google Sheets (Contacted) | `n8n-nodes-base.googleSheets` | update |
| Log & Audit Trail | `n8n-nodes-base.googleSheets` | append |
| Wait Until Follow-up Date | `n8n-nodes-base.wait` | default |
| Check Response Status | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Customer Replied? | `n8n-nodes-base.if` | default |
| Update Status (Interested/Meeting) | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Send Reminder Email | `n8n-nodes-base.sendInBlue` | default |
| Send Reminder WhatsApp | `n8n-nodes-base.whatsApp` | send |
| Create Call Task (in Sheet) | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Notify Sales Team (Follow-up) | `n8n-nodes-base.slack` | default |
| Repeat Until Response / Stop | `n8n-nodes-base.noOp` | default |
| Parse AI Classification1 | `n8n-nodes-base.code` | default |
| Generate Lead ID | `n8n-nodes-base.set` | default |
| Wait | `n8n-nodes-base.wait` | default |
| Set Source Information | `n8n-nodes-base.set` | default |
| New Lead Found | `n8n-nodes-base.googleSheetsTrigger` | default |
| Loop Over Leads | `n8n-nodes-base.splitInBatches` | default |
| Already Contacted? | `n8n-nodes-base.if` | default |
| Start AI Call (ElevenLabs + Twilio) | `n8n-nodes-base.httpRequest` | default |
| Wait For Call To End | `n8n-nodes-base.wait` | default |
| Get Call Summary & Outcome | `n8n-nodes-base.httpRequest` | default |
| Update Lead Row | `n8n-nodes-base.googleSheets` | update |
| Skip This Lead | `n8n-nodes-base.noOp` | default |
| Slack Notification (Customer Interested) | `n8n-nodes-base.slack` | default |
| IF Call Completed? | `n8n-nodes-base.if` | default |
| Wait 30 Seconds | `n8n-nodes-base.wait` | default |
| Customer Interested? | `n8n-nodes-base.if` | default |
| Execute a SQL query | `n8n-nodes-base.mySql` | executeQuery |

## Source

Prepared from the owner-supplied export `Final Lead Management Automation With Power BI.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Lead intake and classification canvas — User-supplied workflow screenshot.** Partial historical workflow capture. Node layout and settings may differ from the current sanitized export; no runtime pass is inferred.

![Lead intake and classification canvas](../../docs/images/workflow-screenshots/lead-intake-and-classification.jpeg)

Related visuals:

- [AI CRM dashboard overview](../../docs/images/dashboard-concepts/ai-crm-overview.jpeg) — Dashboard concept. Illustrative dashboard; visible contact records and metrics have not been established as synthetic or verified production data.
- [Google Sheets to Power BI data flow](../../docs/images/lead-designs/sheets-to-power-bi-flow.png) — Design reference. Proposed push/synchronization flow, not proof of a live reporting connection.

[Browse all 35 images](../../docs/GALLERY.md).

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Lead webhook or new sheet row |
| Control | Sales manager approval |
| Expected output | Lead activity, request receipts and report data |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Use the webhook path with a synthetic lead and approve a complete draft. Check each submission receipt, the lead status and the audit row. Exercise the spreadsheet call branch separately with a consented test number.
3. Reject approval or return an incomplete draft. Simulate one channel failure and compare the per-channel states. Reconcile any accepted channel before resubmitting.

### Evidence and reproduction

- The nine archived cases cover webhook outreach. The reporting destination, call path and follow-up stop policy each need a separate connected rehearsal. [9/9 cases](../../docs/evidence/2026-12-15/lead-outreach-reporting.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
