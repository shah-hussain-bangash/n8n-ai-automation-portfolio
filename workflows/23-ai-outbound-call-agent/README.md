# AI Outbound Call Agent

Google Sheets lead trigger, contacted-state check, ElevenLabs/Twilio outbound-call request, delayed conversation lookup and lead-row update.

**Status:** Inactive export. Nine local n8n scenarios passed with synthetic leads and a loopback ElevenLabs endpoint. The run verified the path up to a simulated sheet-update boundary. [Execution evidence](../../docs/evidence/2026-12-15/ai-outbound-call-agent.json).

## Architecture

Entry points: `New Lead Found`

Integrations: Google Sheets, ElevenLabs conversational AI, Twilio phone integration.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- Configure ELEVENLABS_AGENT_ID and ELEVENLABS_PHONE_NUMBER_ID workflow variables, API credentials and the lead spreadsheet schema.
- After the fixed delay, the workflow checks the conversation once. A non-completed result stops the run for review. Configure polling and test real call timing before relying on scheduled calls.
- An unconfirmed call or incomplete conversation stops the batch. Reconcile the provider result before replaying that lead. Test replay handling and sheet row matching with a test spreadsheet.
- Validate phone normalization, duplicate-call prevention and row matching. Use only a consented test number for runtime verification.
- Configure a stable sheet row key and explicit output column mappings before activation.

## Validation

11 nodes and 13 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Local execution covered request construction and accepted, rejected, processing, and failed responses. Live calls and Google Sheets writing require separate tests.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| New Lead Found | `n8n-nodes-base.googleSheetsTrigger` | default |
| Loop Over Leads | `n8n-nodes-base.splitInBatches` | default |
| Already Contacted? | `n8n-nodes-base.if` | default |
| Start AI Call (ElevenLabs + Twilio) | `n8n-nodes-base.httpRequest` | default |
| Call accepted? | `n8n-nodes-base.if` | default |
| Wait For Call To End | `n8n-nodes-base.wait` | default |
| Get Call Summary & Outcome | `n8n-nodes-base.httpRequest` | default |
| Conversation complete? | `n8n-nodes-base.if` | default |
| Call outcome requires review | `n8n-nodes-base.stopAndError` | default |
| Update Lead Row | `n8n-nodes-base.googleSheets` | update |
| Skip This Lead | `n8n-nodes-base.noOp` | default |

## Source

Prepared from the owner-supplied export `AI Outbound Call Agent (ElevenLabs + Twilio).json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Outbound AI call architecture — Design reference.** Includes proposed knowledge-base and logging capabilities beyond the workflow export; verify actual implementation in project 23.

![Outbound AI call architecture](../../docs/images/voice-designs/outbound-ai-call-design.jpeg)

[Browse all 35 images](../../docs/GALLERY.md).

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Eligible new sheet row |
| Control | Eligibility gate |
| Expected output | Call acceptance, status poll and writeback |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Use an eligible synthetic row, a test agent and a consented number. Correlate call acceptance, the conversation lookup and the final row state.
3. Return an unconfirmed call or a conversation that remains in progress. Inspect the provider before retrying. The workflow checks the conversation once after its configured delay.

### Evidence and reproduction

- The archived run used a loopback ElevenLabs endpoint and a simulated sheet update. Live call timing and customer outcomes remain open. [9/9 cases](../../docs/evidence/2026-12-15/ai-outbound-call-agent.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
