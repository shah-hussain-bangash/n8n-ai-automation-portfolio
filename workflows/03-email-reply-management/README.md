# AI Email Reply Management

IMAP email intake, lead lookup in Google Sheets, AI intent analysis, status routing, Slack notifications, meeting confirmation, and audit logging.

**Status:** Inactive export. Eleven local n8n scenarios passed with synthetic messages and simulated services. [Execution evidence](../../docs/evidence/2026-12-15/ai-email-reply-management.json).

## Architecture

Entry point is the IMAP email trigger.

Integrations: IMAP mailbox, Google Sheets, OpenAI, Slack.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- The source name mentions Outlook; the actual trigger is IMAP. Configure mailbox access appropriate to the provider.
- The parser accepts a JSON string or an object. An unrecognized or malformed result is logged for review with the existing lead status preserved.
- Meeting requests reach the sales confirmation notification. The legacy fixed-time Calendar node is disabled. Check live notifications in a test channel before activation.

## Validation

27 nodes and 26 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Local n8n exercised reply filtering, model parsing, lead matching, routing, audit mapping, and manual meeting confirmation with simulated services.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| IF (Is Reply?) | `n8n-nodes-base.if` | default |
| Extract Details | `n8n-nodes-base.code` | default |
| Has Sender Email? | `n8n-nodes-base.if` | default |
| Google Sheets Get Row(s) | `n8n-nodes-base.googleSheets` | default |
| IF (Lead Found?) | `n8n-nodes-base.if` | default |
| Google Sheets Update Row | `n8n-nodes-base.googleSheets` | update |
| OpenAI - Analyze Reply | `@n8n/n8n-nodes-langchain.openAi` | default |
| Parse AI Response | `n8n-nodes-base.code` | default |
| Route by Intent | `n8n-nodes-base.switch` | default |
| Update Lead Status (Interested) | `n8n-nodes-base.googleSheets` | update |
| Slack Notification (Customer Interested) | `n8n-nodes-base.slack` | default |
| Create Call Task (Interested) | `n8n-nodes-base.googleSheets` | append |
| Update Lead Status (Meeting Requested) | `n8n-nodes-base.googleSheets` | update |
| Create Calendar Event (Meeting) | `n8n-nodes-base.googleCalendar` | disabled |
| Slack Notification (Meeting Requested) | `n8n-nodes-base.slack` | default |
| Update Lead Status (Question) | `n8n-nodes-base.googleSheets` | update |
| Slack Notification (Question Received) | `n8n-nodes-base.slack` | default |
| Update Lead Status (Lost) | `n8n-nodes-base.googleSheets` | update |
| Slack Notification (Not Interested) | `n8n-nodes-base.slack` | default |
| Update Lead Status (Callback Needed) | `n8n-nodes-base.googleSheets` | update |
| Create Call Task (Priority High) | `n8n-nodes-base.googleSheets` | append |
| Slack Notification (Callback Needed) | `n8n-nodes-base.slack` | default |
| Append to Audit Log | `n8n-nodes-base.googleSheets` | append |
| Notify Sales Team | `n8n-nodes-base.slack` | default |
| Slack Alert - Lead Not Found | `n8n-nodes-base.slack` | default |
| Ignore Email (Not a Reply) | `n8n-nodes-base.noOp` | default |
| Email Trigger (IMAP) | `n8n-nodes-base.emailReadImap` | default |

## Source

Prepared from the owner-supplied export `Email Reply Automation (Outlook + Google Sheets).json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No production performance metrics or screenshots are claimed.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | IMAP message |
| Control | Human confirmation for meeting requests |
| Expected output | Routed follow-up and lead status |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Deliver a synthetic reply from a sender already present in the CRM sheet. Check the intent, selected row, audit status and sales confirmation request for a meeting.
3. Send a new enquiry and a reply with malformed intent output. Confirm the malformed reply gets reviewed with the existing lead status preserved. Verify the linked thread before resuming a delayed notification.

### Evidence and reproduction

- The archived cases used synthetic IMAP messages, model output and sink responses. Recheck mailbox and notification credentials on test accounts. [11/11 cases](../../docs/evidence/2026-12-15/ai-email-reply-management.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
