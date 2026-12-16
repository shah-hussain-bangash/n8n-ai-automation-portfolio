# Confirming the AED budget amount before Odoo writeback

The [inactive lead workflow](../../../workflows/01-ai-real-estate-lead-management/README.md) requires a single matching AED amount from a recognized budget clause before writing a numeric classification to Odoo. An unrelated fee, an unrecognized amount, a mismatch or competing claims can cause a `budget_amount_unverified` hold. The earlier currency and buyer intent holds still apply.

| Native n8n case | Result |
| --- | --- |
| Matching AED budget with approval | Intake and classification reached the simulated CRM. The approved case completed both simulated delivery calls. |
| Unspecified budget currency | Held with `budget_currency_unconfirmed`. |
| Conflicting buyer intent in Arabic | Held with `buyer_intent_conflict`. |
| Unlabelled purchase budget plus separate AED application fee | Held with `budget_amount_unverified`. |
| Stated Arabic budget of AED 750,000 with a proposed AED 800,000 value | Held with `budget_amount_unverified`. |
| Missing email, denied approval and string-valued approval | Preserved the existing stops and made no delivery calls. |

The four held cases made zero simulated classification writeback, draft, approval or delivery calls. The initial intake lookup and update occurred before each hold. The reason appears in the failed execution for operator review.

English and Arabic contract cases cover formatted digits, decimals, scaled figures, competing amounts, negation and embedded directives. A diagnostic replay using the same 12 [archived bilingual enquiries](../../evaluation/unseen-intent-2026-12-16/README.md) increased holds from 4 to 6. The two newly held enquiries had legitimate AED budgets written as compound Arabic amounts that the parser did not verify. Those holds trade automatic coverage for a manual check. They are not classification accuracy improvements.

The [native JSON report](lead-budget-amount-review-n8n.json) is from the checksum-verified [Actions artifact](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49759989069). It records eight scenarios in n8n 2.50.6, using loopback CRM, model, approval and delivery fixtures. Live Odoo and customer delivery were outside the rehearsal.
