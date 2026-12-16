# Written Arabic compound budget verification

The [inactive lead workflow](../../../workflows/01-ai-real-estate-lead-management/README.md) now recognizes explicit Arabic AED budget expressions made from descending million, thousand and unit groups. The review gate compares the complete amount to the proposed classification. Recognized competing amounts, partial matches and unsupported wording still go to review.

| Native n8n case | Result |
| --- | --- |
| Full compound amount with a proposed AED 1,750,000 | Reached simulated classification writeback and drafting. The simulated denial then stopped both delivery channels. |
| Same enquiry with AED 750,000 proposed | Held with `budget_amount_unverified` before classification writeback, drafting, approval or delivery. |
| Previously approved numeric budget | Still reached both simulated delivery channels after approval. |

The [native JSON report](lead-arabic-compound-budget-n8n.json) covers ten cases using n8n 2.50.6 and loopback substitutes for CRM, model, approval and delivery. It was verified against the checksum reported by [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49765761950). The workflow fingerprint is in the report.

## Archived enquiry replay

Both revisions ran the same classification validator and assessed the same 12 [archived bilingual enquiries](../../evaluation/unseen-intent-2026-12-16/README.md) and raw Qwen outputs.

| Previously held Arabic budget | Previous review | Revised review |
| --- | --- | --- |
| AED 1,750,000 | Amount unverified | Budget match cleared the hold |
| AED 1,900,000 | Amount unverified | Budget match cleared the hold |
| AED 3,750,000 | Amount unverified and buyer-intent conflict | Buyer-intent conflict still held the case |
| AED 2,000,000 in the dual form | Amount unverified and buyer-intent conflict | Buyer-intent conflict still held the case |

The replay went from six held cases to four. This is evidence for the deterministic budget check on previously used cases. It does not establish that their classifications are accurate or that arbitrary Arabic amounts are understood. Unsupported wording and fractions can still require review. Live Odoo and customer delivery were outside the rehearsal.
