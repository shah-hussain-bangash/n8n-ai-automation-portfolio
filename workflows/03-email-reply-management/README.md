# AI Email Reply Management

IMAP email intake, lead lookup in Google Sheets, AI intent analysis, status routing, Slack notifications, meeting confirmation, and audit logging.

**Status:** Inactive export. Eleven December 15 n8n scenarios passed with synthetic messages and simulated services. [Execution evidence](../../docs/evidence/2026-12-15/ai-email-reply-management.json).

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

28 nodes and 27 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Local n8n exercised reply filtering, model parsing, lead matching, routing, audit mapping, and manual meeting confirmation with simulated services.

## Reproduce the decision guards

A reply reaches the CRM update only when one returned row has a usable lead ID and a matching sender email. An ambiguous or failed lookup goes to CRM review. Runs with multiple extracted replies go to review for individual handling.

Keep Lead ID unique in the CRM sheet because the write nodes use that key. After a unique sender match, the workflow can record receipt metadata. Intent-based status updates require a supported intent and a valid confidence score of at least 80. The threshold is a conservative routing rule. Model-reported confidence has not been calibrated against real responses. Lower, invalid or missing confidence and provider errors take the audit and review path.

With n8n 2.50.6 and Python 3 installed, run from the repository root.

```bash
python3 scripts/rehearse_email_reply_guards.py
```

The rehearsal uses native n8n routing with synthetic email and simulated Sheets, OpenAI and Slack. Test your mailbox and authorized destinations before connected use.

All ten cases passed on n8n 2.50.6 at commit `c591087eea56ea3de84e10c4f04a41b3e284631f`. The archived JSON is the original output from the checksum-verified Actions artifact. [Execution report](../../docs/evidence/2026-12-16/email-reply-guards-native.json) · [CI run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49736908240)

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| IF (Is Reply?) | `n8n-nodes-base.if` | default |
| Extract Details | `n8n-nodes-base.code` | default |
| Has Sender Email? | `n8n-nodes-base.if` | default |
| Google Sheets Get Row(s) | `n8n-nodes-base.googleSheets` | default |
| Validate Lead Lookup | `n8n-nodes-base.code` | verify one matching row |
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
