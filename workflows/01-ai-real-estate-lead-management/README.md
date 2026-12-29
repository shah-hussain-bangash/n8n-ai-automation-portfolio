# AI Real Estate Lead Management

Webhook and manual intake, Odoo duplicate checks, AI classification and response drafting, Slack approval, email/WhatsApp outreach and follow-up.

**Status** Inactive export for configuration and review. See the [isolated approval routing report](approval-execution.json) and the local Odoo rehearsal below for the tested paths.

## Architecture

Entry points: `Lead Webhook (HTTP)`, `Manual Entry (Backend Form)`

Integrations: Odoo, OpenAI, Slack, Brevo, WhatsApp Business, Power BI HTTP endpoint.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- The manual form uses display labels while downstream expressions read the webhook body. Normalize the form payload before enabling this entry path.
- The Power BI HTTP destination is a placeholder; configure a supported destination and verify its schema.
- Confirm response and conversion checks query current CRM state before scheduling follow-ups.

## Validation

The [static validation report](validation.json) covers JSON parsing, unique node names and IDs, and connection targets.

### Reproduce the native Odoo CRM rehearsal

For a browser entry point and actual published webhook, use the [website enquiry rehearsal](../../examples/website-enquiry/README.md). It adds a protected webhook identifier and HTTP response nodes to a separate seven-node CRM slice; it does not activate this complete production export or its outbound nodes.

On 5 December 2026, n8n 2.50.6 ran three sequential cases against a disposable Odoo Community 19.0 database. The missing-email case stopped before lookup, the new enquiry created one CRM record and replay updated that same record. [Recorded execution](odoo-crm-execution.json)

![Odoo CRM showing the synthetic enquiry with the description updated by the replay](odoo-crm-replay.png)

Start a disposable Odoo Community 19 database with CRM and the RPC addon enabled on loopback. Set `ODOO_REHEARSAL_DB` and `ODOO_REHEARSAL_API_KEY` in the shell. Create the key for a dedicated test user allowed to search, create and update CRM leads in that database. The exported Odoo v2 nodes use the **Odoo API (API Key)** credential and the JSON-2 endpoint. Run from the repository root with n8n 2.50.6 on `PATH`.

```bash
python3 scripts/rehearse_lead_odoo.py --odoo-url http://127.0.0.1:8069
```

The runner executes the exported validation and CRM nodes with three synthetic inputs. It verifies that missing email stops before lookup, that a new enquiry creates one record and that a replay updates that same record. It reads Odoo independently after each run and prints aggregate JSON with the workflow hash and software versions. Each run uses a fresh synthetic email address. Model classification, Slack approval and outbound delivery are outside this rehearsal.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Lead Webhook (HTTP) | `n8n-nodes-base.webhook` | default |
| Validate Required Fields | `n8n-nodes-base.if` | default |
| Duplicate Lead Check (Odoo) | `n8n-nodes-base.odoo` | default |
| Duplicate Found? | `n8n-nodes-base.if` | default |
| Update Existing Lead in Odoo | `n8n-nodes-base.odoo` | update |
| AI Classification (OpenAI / GPT) | `@n8n/n8n-nodes-langchain.openAi` | default |
| Create New Lead in Odoo | `n8n-nodes-base.odoo` | create |
| Invalid Lead - Missing Fields | `n8n-nodes-base.noOp` | default |
| Manual Entry (Backend Form) | `n8n-nodes-base.formTrigger` | default |
| Save AI Data to Odoo Lead | `n8n-nodes-base.odoo` | update |
| AI Draft Response (OpenAI / GPT) | `@n8n/n8n-nodes-langchain.openAi` | default |
| Format Email (HTML/Text) | `n8n-nodes-base.set` | default |
| Format WhatsApp Template | `n8n-nodes-base.set` | default |
| Attach Brochure / Project Details | `n8n-nodes-base.set` | default |
| Slack Lead Summary (Private Channel) | `n8n-nodes-base.slack` | default |
| Slack Message With Actions | `n8n-nodes-base.slack` | default |
| Human Approval (Sales Manager) | `n8n-nodes-base.slack` | sendAndWait |
| Approved? | `n8n-nodes-base.if` | default |
| Send Brevo Email (Approved Template) | `n8n-nodes-base.sendInBlue` | default |
| Send WhatsApp (Approved Template) | `n8n-nodes-base.whatsApp` | send |
| Update Odoo CRM Lead Status | `n8n-nodes-base.odoo` | update |
| Attach Follow-up Activity in Odoo | `n8n-nodes-base.odoo` | create |
| Notify Sales Team (Internal Note) | `n8n-nodes-base.slack` | default |
| Store Lead Data (Summary) | `n8n-nodes-base.set` | default |
| Send Data to Power BI | `n8n-nodes-base.httpRequest` | default |
| Wait / Delay (Until Follow-up Date) | `n8n-nodes-base.wait` | default |
| Follow-up Reminder (Internal Slack) | `n8n-nodes-base.slack` | default |
| AI Generate Follow-up Message | `@n8n/n8n-nodes-langchain.openAi` | default |
| Send Follow-up Email (If No Response) | `n8n-nodes-base.sendInBlue` | default |
| Send Follow-up WhatsApp (If No Response) | `n8n-nodes-base.whatsApp` | send |
| Lead Converted? | `n8n-nodes-base.if` | default |
| Mark as Won in Odoo CRM | `n8n-nodes-base.odoo` | update |
| End | `n8n-nodes-base.noOp` | default |
| Continue Nurture Sequence | `n8n-nodes-base.noOp` | default |
| Return to Sales Team for Review | `n8n-nodes-base.slack` | default |

## Source

Prepared from the owner-supplied export `Real Estate Lead Management (AI).json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Odoo CRM automation architecture — Design reference.** Broader target architecture; source adapters and Power BI reporting shown here are not all configured in the supplied exports.

![Odoo CRM automation architecture](../../docs/images/lead-designs/odoo-crm-automation.png)

Related visuals:

- [End-to-end lead management architecture](../../docs/images/lead-designs/end-to-end-lead-management.png) — Design reference. Diagram completion, production-readiness and benefit claims are source artwork labels, not validated publication results.

[Browse all 35 images](../../docs/GALLERY.md).

## Supplemental lead qualification and CRM reconciliation reference

[Local reference and test scope](lead-safety-reference/README.md) covers normalized intake, transactional duplicate prevention, explicit revision-bound review, independent simulated CRM and won-state verification, and fixture-only conversion reporting. It does not alter the inactive n8n export or verify live provider operations. Notification and Slack paths remain outside the supplemental audit.

[29/29 verified local and hosted cases](../../docs/evidence/2026-12-29/lead-safety-reference.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52520264322). Evidence matches the local implementation hash. The reference holds conflicting identities, prevents a repeated claim, requires a current qualified revision and confirmed matching fictional CRM record for synthetic won counts, and emits no analytics events. Live provider integration remains outside this rehearsal.

### Source control follow-up

[Read-only review](../../docs/evidence/2026-12-29/lead-source-control-review.json) confirms the exact source title, unpublished status, no webhook authentication and immediate acknowledgement. Odoo lookup and won-update controls were inspected without credentials or records; the duplicate lookup field options were unavailable. Do not activate the source until trusted intake, canonical matching, replay/ambiguity handling and independent CRM readback are verified in a dedicated authorized test environment. No live conversion or Slack work is claimed. The historical inactive public export is unchanged.
