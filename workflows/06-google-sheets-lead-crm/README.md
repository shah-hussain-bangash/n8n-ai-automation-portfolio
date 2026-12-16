# Google Sheets Lead CRM

Webhook intake, duplicate checks, AI drafts, Slack approval, email and WhatsApp submission receipts, Google Sheets logging, and manual call follow-up tasks.

**Status:** Inactive by default. Intake, outreach, and follow-up routing were rehearsed with synthetic leads and simulated integrations.

## Architecture

Entry points: `Lead Webhook (HTTP)`

Integrations: Google Sheets, OpenAI, Slack, Brevo, WhatsApp Business, Power BI HTTP endpoint.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Run a connected test with synthetic leads. Verify duplicate handling, lead rows, the audit tab, provider receipts, and the call task tab before activation.

## Review before activation

- Give each existing lead a unique `Lead ID`. Normalize older email entries in the CRM tab and resolve existing collisions before importing lowercased addresses.
- Configure the approved WhatsApp template and its parameters. The exported `hello_world|en_US` value is a sample.
- Follow-up looks up the same Lead ID. A single matching `Contacted` lead marked `No Reply` can get a manual call task. A confirmed reply records `Replied` for a previously contacted lead. Automated reminders are disabled.
- Power BI and the AI scoring nodes are disconnected reference paths.

## Validation

The corrected workflow passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **0 of 12**. The tests checked intake validation, lookup faults and ambiguous matches, approval, submission results, and follow-up when the lead row is missing, ambiguous, or unrelated.

![Twelve isolated execution results for Google Sheets Lead CRM](../../docs/images/execution-evidence/google-sheets-lead-crm.png)

[Execution evidence](../../docs/evidence/2026-12-15/google-sheets-lead-crm.json) · [Structural validation](validation.json). The runs used synthetic leads and simulated Sheets, AI, Slack and outbound providers. Live sheet writes, delivery, and scheduling remain unverified.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Lead Webhook (HTTP) | `n8n-nodes-base.webhook` | default |
| Validate Required Fields | `n8n-nodes-base.if` | default |
| Send Error Alert (Slack) | `n8n-nodes-base.slack` | default |
| Search Existing Lead | `n8n-nodes-base.googleSheets` | read |
| Resolve Lead Lookup | `n8n-nodes-base.code` | default |
| Lead Lookup Usable? | `n8n-nodes-base.if` | default |
| Duplicate Found? | `n8n-nodes-base.if` | default |
| Update Existing Lead | `n8n-nodes-base.googleSheets` | update |
| Create New Lead | `n8n-nodes-base.googleSheets` | append |
| AI Classify & Score Lead | `@n8n/n8n-nodes-langchain.openAi` | default |
| Parse AI Classification | `n8n-nodes-base.code` | default |
| Save AI Data to Google Sheets | `n8n-nodes-base.googleSheets` | appendOrUpdate |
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
| Push Data to Power BI | `n8n-nodes-base.httpRequest` | default |
| Log & Audit Trail | `n8n-nodes-base.googleSheets` | append |
| Follow-up Scheduled? | `n8n-nodes-base.if` | default |
| Wait Until Follow-up Date | `n8n-nodes-base.wait` | default |
| Check Response Status | `n8n-nodes-base.googleSheets` | read |
| Resolve Follow-up Route | `n8n-nodes-base.code` | default |
| Customer Replied? | `n8n-nodes-base.if` | default |
| Update Status (Interested/Meeting) | `n8n-nodes-base.googleSheets` | update |
| Send Reminder Email | `n8n-nodes-base.sendInBlue` | disabled |
| Send Reminder WhatsApp | `n8n-nodes-base.whatsApp` | disabled |
| Create Call Task (in Sheet) | `n8n-nodes-base.googleSheets` | appendOrUpdate by Lead ID |
| Notify Sales Team (Follow-up) | `n8n-nodes-base.slack` | default |
| Repeat Until Response / Stop | `n8n-nodes-base.noOp` | disabled |
| Save AI Data to Google Sheets1 | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Parse AI Classification1 | `n8n-nodes-base.code` | default |
| Generate Lead ID | `n8n-nodes-base.set` | default |

## Source

Prepared from the owner-supplied export `Complete Lead Management Automation (Google Sheets CRM).json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Lead approval and follow-up canvas — User-supplied workflow screenshot.** Partial historical canvas; unresolved configuration warnings remain visible in the supplied image.

![Lead approval and follow-up canvas](../../docs/images/workflow-screenshots/lead-approval-and-follow-up.jpeg)

Related visuals:

- [Lead follow-up task canvas](../../docs/images/workflow-screenshots/lead-follow-up-tasks.jpeg) — User-supplied workflow screenshot. Partial historical canvas with a noOp stop node and configuration warnings; it is not a completed-runtime certificate.
- [Lead intake and approval canvas](../../docs/images/workflow-screenshots/lead-intake-and-approval.jpeg) — User-supplied workflow screenshot. Partial historical canvas of intake, duplicate handling, drafting and approval; may differ from current exports.

[Browse all 35 images](../../docs/GALLERY.md).

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Lead webhook |
| Control | Sales manager approval |
| Expected output | Lead identity, activity and follow-up writes |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Seed one test lead with a stable Lead ID and submit matching webhook inputs with varied email casing. Approve one complete draft and verify the CRM, audit and manual call task tabs.
3. Make the lead lookup ambiguous or fail a delivery channel. Verify that the workflow stops or records the individual provider result. Resolve row collisions before retrying a follow-up.

### Evidence and reproduction

- Compare the archived intake, outreach and follow-up cases. Concurrent sheet edits and connected provider receipts require an isolated test. [12/12 cases](../../docs/evidence/2026-12-15/google-sheets-lead-crm.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
