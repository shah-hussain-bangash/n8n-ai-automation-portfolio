# AI Real Estate Lead Management

An n8n workflow that qualifies English and Arabic property enquiries, checks for duplicate Odoo leads, verifies proposed budget amounts, and routes initial outreach through a sales-manager approval.

**Status** Inactive workflow export. A native n8n rehearsal passed 10 scenarios using synthetic enquiries and simulated CRM, model, approval and delivery services.

[Workflow export](workflow.json) · [Configuration](CONFIGURATION.md) · [Case study and video](../../docs/REAL_ESTATE_LEAD_CASE_STUDY.md) · [Execution evidence](../../docs/evidence/2026-12-16/lead-arabic-compound-budget-review.md)

## Workflow steps

1. **Validate intake.** The webhook checks for a name and email. Missing required fields stop the enquiry before CRM lookup.
2. **Find or create the lead.** The Odoo lookup uses the enquiry email. An existing match takes the update path, and a new enquiry takes the create path.
3. **Classify and verify.** The model proposes lead type, investment intent, location and budget. The workflow checks response types and compares a proposed numeric budget with an explicit AED amount from the enquiry. Supported written Arabic compounds must match in full. Unconfirmed currency, a mismatched amount or conflicting buyer intent can stop classification writeback.
4. **Draft the initial follow-up.** The drafting request carries the original enquiry as a JSON string. The workflow validates both channel drafts and escapes email text before including it in HTML. An invalid or mismatched draft for an Arabic enquiry can use a fixed Arabic acknowledgement.
5. **Request approval.** The initial email and WhatsApp route requires boolean `true` from Slack approval. Denial or a string approval value takes the review path.
6. **Record the outcome.** The approved route calls email and WhatsApp, then updates the Odoo status. Follow-up scheduling and reporting are present in the export. Their provider behavior is outside the rehearsal below.

A classification hold occurs after intake and before the AI classification write, draft and initial outreach. Inspect the reason in the n8n execution and review the existing intake record in Odoo. The reason codes distinguish `budget_currency_unconfirmed`, `budget_amount_unverified` and `buyer_intent_conflict`. Unsupported or ambiguous budget expressions can require a manual check.

## Run the checks locally

Use Node.js 24 and Python 3 from the repository root. The contract tests read the exported workflow. The rehearsal uses n8n 2.50.6 on your `PATH` and starts a temporary loopback fixture. It substitutes provider endpoints and bypasses Slack summary posts in the tested path, so no provider credentials are needed.

```bash
node --test scripts/rehearse_lead_model_contract.mjs scripts/test_lead_model_evaluation.mjs scripts/test_local_lead_inference.mjs
python3 scripts/rehearse_lead_approval.py
```

Use the installation command in [the CI definition](../../.github/workflows/n8n-rehearsals.yml) to reproduce the n8n version. The Python rehearsal prints per-scenario endpoint calls and a workflow SHA-256. Compare them with the [archived JSON](../../docs/evidence/2026-12-16/lead-arabic-compound-budget-n8n.json).

## What the evidence shows

| Scenario | Result in the isolated rehearsal |
| --- | --- |
| New approved enquiry | Created one simulated CRM lead, saved classification, and reached email and WhatsApp after approval. |
| Duplicate with denied or string-valued approval | Updated the existing lead and reached review without a delivery call. |
| Missing email | Stopped before CRM lookup. |
| Unconfirmed currency, conflicting intent, an unrelated AED fee or a mismatched amount | Held before classification writeback and drafting. An intake write could already have occurred. |
| Arabic AED 1,750,000 and a proposed AED 750,000 for the same enquiry | The full amount reached simulated writeback. The partial amount stopped for review. |

The separate [Qwen evaluation](../../docs/evaluation/unseen-intent-2026-12-16/README.md) passed 1 of 12 fresh synthetic cases in its archived run. This assesses model output; the ten rehearsal cases assess workflow routing against controlled responses. The [archived budget replay](../../docs/evidence/2026-12-16/lead-arabic-compound-budget-review.md#archived-enquiry-replay) reduced review holds from six to four across 12 previously used cases. Two valid Arabic budgets cleared, while buyer-intent safeguards continued to hold other cases.

## Connect a test instance

1. Import [workflow.json](workflow.json) into an isolated n8n instance and check node compatibility.
2. Complete [the configuration checklist](CONFIGURATION.md) with dedicated test accounts, resources and synthetic leads. Configure Odoo mappings, the Slack approver, and email and WhatsApp destinations for the test environment.
3. Capture an n8n execution and the matching sandbox Odoo ID for a new enquiry. Replay the same email and verify it updates the same lead. Submit an incomplete enquiry and check that no CRM write occurs.
4. Verify the approval and denial paths against test destinations and record provider receipts before activation. Confirm current CRM response and conversion state before scheduling any follow-up.

The manual form uses display labels while the downstream expressions read the webhook body. Normalize that payload before enabling the form. Configure and verify the Power BI destination separately. Connected Odoo, Slack, Brevo and WhatsApp runs and production outcomes remain open.

<details>
<summary>Export inventory and earlier evidence</summary>

The current export contains 42 nodes and 41 connections. The [original static validation snapshot](validation.json) describes an earlier export. [Earlier intake rehearsal](../../docs/evidence/2026-12-16/lead-contract-intake-n8n.json) · [Earlier draft context rehearsal](../../docs/evidence/2026-12-16/lead-draft-context-n8n.json) · [Model evaluation guide](../../docs/evaluation/LEAD_MODEL_EVALUATION.md)

| Node | Type | Exported operation |
| --- | --- | --- |
| Sticky Note 026ab2ff | `n8n-nodes-base.stickyNote` | default |
| Sticky Note a6d2f48d | `n8n-nodes-base.stickyNote` | default |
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
| Validate AI Classification | `n8n-nodes-base.code` | validate classification fields |
| Validate AI Draft | `n8n-nodes-base.code` | validate and format plain text |
| Assess Classification Writeback | `n8n-nodes-base.code` | evaluate budget and intent |
| Classification Cleared for Writeback? | `n8n-nodes-base.if` | choose writeback or hold |
| Hold Classification for Review | `n8n-nodes-base.stopAndError` | record review reason and stop |

</details>

## Source

Prepared from the owner-supplied export `Real Estate Lead Management (AI).json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Odoo CRM automation architecture.** This design reference shows the broader target architecture. Some source adapters and Power BI reporting still require configuration.

![Odoo CRM automation architecture](../../docs/images/lead-designs/odoo-crm-automation.png)

Related visuals:

- [End-to-end lead management architecture](../../docs/images/lead-designs/end-to-end-lead-management.png) — Design reference. Diagram completion, production-readiness and benefit claims are source artwork labels, not validated publication results.

[Browse all 35 images](../../docs/GALLERY.md).
