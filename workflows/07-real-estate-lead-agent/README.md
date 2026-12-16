# Real Estate Lead Agent

Webhook intake, Odoo opportunity lookup and creation, AI classification and drafts, Slack approval, and Brevo and WhatsApp submission tracking.

**Status:** Inactive by default. Native Odoo nodes were rehearsed against a local test endpoint. AI, Slack and message providers were simulated.

## Architecture

Entry points: `Lead Webhook`

Integrations: Odoo, OpenAI, Slack, Brevo, WhatsApp Cloud API, Power BI HTTP endpoint.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Run a connected rehearsal with an isolated Odoo database and consented test recipients. Check the Odoo opportunity ID, the posted Slack review, and both submission receipts before activation.

## Review before activation

- Use a valid sender and WhatsApp endpoint. The WhatsApp path requires boolean `whatsappOptIn: true` and an international phone number. Verify the configured messaging policy allows the text reply.
- Each new enquiry is classified independently. Session memory was removed from the webhook classification path.
- Existing opportunities retain their ID and prior notes. Duplicate enquiries update the existing opportunity and stop before automated outreach.
- Power BI is disconnected and disabled pending a configured reporting destination.

## Validation

The corrected workflow passed **12 of 12** local n8n scenarios. The original passed **0 of 12**. Cases covered new and duplicate opportunities, ambiguous matches, unavailable Odoo operations, malformed input, explicit approval, incomplete drafts, WhatsApp eligibility, and per-channel submission receipts.

![Twelve isolated execution results for the real estate lead agent](../../docs/images/execution-evidence/real-estate-lead-agent.png)

[Execution evidence](../../docs/evidence/2026-12-15/real-estate-lead-agent.json) · [Structural validation](validation.json). Live AI, Slack, Odoo and message delivery were outside the rehearsal.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Lead Webhook | `n8n-nodes-base.webhook` | default |
| Validate Required Fields | `n8n-nodes-base.if` | default |
| Normalize Enquiry | `n8n-nodes-base.code` | default |
| Duplicate Lead Check | `n8n-nodes-base.odoo` | getAll |
| Resolve Odoo Match | `n8n-nodes-base.code` | default |
| Odoo Lookup Usable? | `n8n-nodes-base.if` | default |
| Duplicate Found? | `n8n-nodes-base.if` | default |
| Update Existing Lead | `n8n-nodes-base.odoo` | update |
| Create Odoo Opportunity | `n8n-nodes-base.odoo` | create |
| Odoo Opportunity Ready? | `n8n-nodes-base.if` | default |
| AI Classification | `@n8n/n8n-nodes-langchain.agent` | default |
| Classification Model | `@n8n/n8n-nodes-langchain.lmChatOpenAi` | default |
| Classification Schema | `@n8n/n8n-nodes-langchain.outputParserStructured` | default |
| AI Draft Response | `@n8n/n8n-nodes-langchain.agent` | default |
| Draft Model | `@n8n/n8n-nodes-langchain.lmChatOpenAi` | default |
| Draft Schema | `@n8n/n8n-nodes-langchain.outputParserStructured` | default |
| Slack Lead Summary | `n8n-nodes-base.slack` | post |
| Human Approval | `n8n-nodes-base.slack` | sendAndWait |
| Validate Approval and Draft | `n8n-nodes-base.code` | default |
| Approved? | `n8n-nodes-base.if` | default |
| Send Brevo Email | `n8n-nodes-base.sendInBlue` | default |
| WhatsApp Eligible? | `n8n-nodes-base.if` | default |
| Send WhatsApp | `n8n-nodes-base.httpRequest` | POST |
| Record Outreach Receipts | `n8n-nodes-base.code` | default |
| Update Odoo CRM | `n8n-nodes-base.odoo` | update |
| Power BI Push | `n8n-nodes-base.httpRequest` | disabled |
| Return to Sales Team | `n8n-nodes-base.slack` | default |
| Invalid Lead - Missing Fields | `n8n-nodes-base.noOp` | default |

## Source

Prepared from the owner-supplied export `Real Estate Lead Automation.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Odoo CRM automation architecture — Design reference.** Broader target architecture; source adapters and Power BI reporting shown here are not all configured in the supplied exports.

![Odoo CRM automation architecture](../../docs/images/lead-designs/odoo-crm-automation.png)

Related visuals:

- [Real estate agent development roadmap](../../docs/images/agent-designs/real-estate-agent-roadmap.png) — Design reference. Strategy, development and deployment phases for a proposed broader agent system.
- [Property recommendation architecture](../../docs/images/agent-designs/property-recommendation-system.png) — Design reference. Proposed recommendation, follow-up and reporting capabilities; percentage and benefit claims are not validated measurements.

[Browse all 35 images](../../docs/GALLERY.md).

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Lead webhook |
| Control | Human approval and draft validation |
| Expected output | Odoo opportunity and outreach receipts |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Submit a synthetic property enquiry to a disposable CRM. Compare the created opportunity with a duplicate replay. A duplicate preserves the original ID and stops before automated outreach.
3. Test an ambiguous Odoo lookup, a denied approval and a phone without WhatsApp opt-in. Check the relevant branch and correlate any accepted channel response before retrying.

### Evidence and reproduction

- Native Odoo nodes used a local endpoint. Model, approval and messaging fixtures were simulated. [12/12 cases](../../docs/evidence/2026-12-15/real-estate-lead-agent.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
