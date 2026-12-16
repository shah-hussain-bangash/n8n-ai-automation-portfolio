# Classification review before Odoo writeback

The [inactive workflow](../../../workflows/01-ai-real-estate-lead-management/README.md) evaluates the proposed AI classification before sending it to Odoo. The hold branch records an n8n execution error with a reason code. Normal cases continue to the existing writeback, drafting and approval path.

| Native n8n scenario | Observed result |
| --- | --- |
| Approved new enquiry with confirmed AED budget | Created intake lead, saved the classification, drafted, received approval and called both simulated delivery services |
| Replayed enquiry with denied approval | Saved classification and forwarded the later denial to the simulated review service |
| Replayed enquiry with string approval value | Treated the value as a denial and made no delivery calls |
| Missing email | Made no external fixture calls |
| Unconfirmed budget currency | Held at `budget_currency_unconfirmed` before AI writeback or drafting |
| Conflicting Arabic buyer intent | Held at `buyer_intent_conflict` before AI writeback or drafting |

Both held executions reached the existing intake update and simulated model classification. They made zero calls to classification writeback, drafting, approval, email or WhatsApp. The original lead may already exist in Odoo. Operators can review the reason in the failed n8n execution and resolve the lead manually. There is no separate work queue or notification.

The [loopback report](lead-classification-review-n8n.json) was extracted from the checksum-verified artifact in [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49757239821). It used n8n 2.50.6 and simulated CRM, model, approval and delivery services. The workflow SHA-256 is recorded in the JSON. The separate Qwen evaluator scores model outputs and does not exercise the writeback hold or live Odoo.

A diagnostic replay of the 12 previously archived [bilingual enquiries](../../evaluation/unseen-intent-2026-12-16/README.md) flagged three recognized intent conflicts and one unconfirmed currency. Other diagnosis errors, such as an unknown purchase-to-let classification, can still pass this check. These results describe a scoped hold rule rather than a general classifier accuracy improvement.
