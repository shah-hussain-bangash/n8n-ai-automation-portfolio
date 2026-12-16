# AI Real Estate Lead Management

Webhook and manual intake, Odoo duplicate checks, AI classification and response drafting, Slack approval, email/WhatsApp outreach and follow-up.

**Status** Inactive export. Archived fixtures verify the earlier intake and approval paths. The regression evidence below covers this revision’s model output guards.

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

39 nodes and 38 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Static checks do not establish expression correctness, API compatibility, delivery success or production readiness. No service was contacted and no messages or calls were sent.

## Model output validation

The classification node requires the expected fields and checks the budget and investment-interest types before sending data to Odoo. Use `null` for unknown numeric or boolean values. The draft gate requires non-empty text for both channels and escapes model-generated email text before adding it to HTML. A model response that fails validation stops the run before the next external action. In that case, the original lead may already exist in Odoo and can be reviewed through the n8n failure.

Run `node --test scripts/rehearse_lead_model_contract.mjs` for the exported validation and graph checks, or `python3 scripts/rehearse_lead_approval.py` with n8n 2.50.6 for the loopback workflow rehearsal. [Local model contract test evidence](../../docs/evidence/2026-12-16/lead-model-contract.json)

GitHub Actions ran the updated export in n8n 2.50.6. The original outputs are retained with the export fingerprint. [Intake report](../../docs/evidence/2026-12-16/lead-contract-intake-n8n.json) · [Approval report](../../docs/evidence/2026-12-16/lead-contract-approval-n8n.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49728336349)

The artifact from tested commit `995e7f7d822ea2b1e457590ea40cdb88d68e1f31` had SHA-256 `c7328918686cf61adda6ee0821ac0a277b6b2713751167fa94540de5b6d16e5d`. The ZIP digest was verified before copying the two reports.

The archived native Odoo rehearsal covers the CRM slice before the model nodes. Real model quality, live provider acceptance and the complete approval journey remain open.

## Evaluate model responses

### Classification review before writeback

The export stops at `Hold Classification for Review` when the lead has conflicting purchase or rental intent, or when the budget currency needs confirmation. A numeric classification budget needs one matching AED amount in a recognized budget clause. An unrelated service fee, an amount that differs from the proposed budget or multiple competing amounts triggers `budget_amount_unverified`. Unconfirmed or mixed currency triggers `budget_currency_unconfirmed`. The check recognizes common written scales and Arabic digits. It recognizes explicit Arabic compound amounts with descending million, thousand and unit groups, including common dual forms. Amounts with unrecognized wording, fractions or competing claims go to review. The checks examine recognized English and Arabic phrases. Unrecognized wording can still pass, so the checks are a review aid.

Review the reason codes in the failed n8n execution. The intake lead may already exist in Odoo because lookup and intake creation or update precede classification. Review the original enquiry on that lead, confirm intent or currency, and correct the CRM entry manually. The held execution ends before AI classification writeback, drafting and delivery. It creates no separate review queue or notification.

The native n8n rehearsal verified both hold reasons and the existing approval paths using loopback test services. [Execution evidence](../../docs/evidence/2026-12-16/lead-classification-review.md)

The amount-matching rehearsal added two budget holds and confirmed that a matching AED budget still reached mock delivery after approval. [Budget amount evidence](../../docs/evidence/2026-12-16/lead-budget-amount-review.md)

The next rehearsal verified whole written Arabic amounts without allowing a partial match to reach writeback. [Arabic compound budget evidence](../../docs/evidence/2026-12-16/lead-arabic-compound-budget-review.md)

The draft receives the original enquiry as a JSON string alongside the lead's name, area and budget. The instructions ask it to match the enquiry language and treat the quoted text as customer data. The approval rehearsal checks that native n8n preserves message text at the simulated model boundary.

The [lead model evaluation](../../docs/evaluation/LEAD_MODEL_EVALUATION.md) provides prepared prompts, an English and Arabic case set, a scorer using the exported output guards, and a draft review rubric. Model inference and independent review require separate execution evidence.

The n8n 2.50.6 rehearsal verified the rendered enquiry in the three cases that reached the simulated draft endpoint. The missing-email case stopped before drafting. The archived JSON is the original lead approval report from the checksum-verified Actions artifact. [Execution report](../../docs/evidence/2026-12-16/lead-draft-context-n8n.json) · [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49738957075)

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
| Validate AI Classification | `n8n-nodes-base.code` | validate classification fields |
| Save AI Data to Odoo Lead | `n8n-nodes-base.odoo` | update |
| AI Draft Response (OpenAI / GPT) | `@n8n/n8n-nodes-langchain.openAi` | default |
| Validate AI Draft | `n8n-nodes-base.code` | validate and format plain text |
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
