# Lead classification replay

The lead workflow fills unknown classification fields before the existing Odoo writeback. A form neighbourhood can fill an unknown area when the first enquiry sentence corroborates it. Explicit English or Arabic phrases for personal purchase, tenancy or buying to let can fill unknown intent and investment interest. Recognized ambiguity, negation and directives cause the rules to abstain. The validator preserves known fields, including the model's budget, and still rejects malformed classifications.

| Automated measure | PR #14 baseline | Revised validator |
| --- | ---: | ---: |
| Lead type matched | 5/6 | 6/6 |
| Investment interest matched | 2/6 | 6/6 |
| Area matched | 1/6 | 6/6 |
| Budget matched | 6/6 | 6/6 |
| Expected classification facts matched | 14/24 | 24/24 |
| Valid draft pairs | 6/6 | 6/6 |
| Full automated cases passed | 0/6 | 6/6 |

The replay applies both workflow validators to the same six archived Qwen outputs, three in English and three in Arabic. These cases informed the rule changes. No additional inference was performed for this scorecard. The improvement measures the workflow's handling of unknowns. It does not establish model accuracy on new enquiries. Per-case provenance identifies whether the area came from the corroborated form field or intent came from an explicit phrase.

[Full scorecard](report.json) · [Synthetic inputs](../lead-bilingual-fresh-cases.json) · [Archived model outputs](../bilingual-draft-2026-12-16/guard-candidate-responses.json) · [Original capture](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49745581909)

The fixture CI job checks out [the pinned baseline](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/be42a221006d60206e21c26b8d0cee5c0c9487cf), runs the replay and compares the scorecard byte for byte. Contract tests cover alternative areas, rentals, investment intent, negation, uncertainty, attempts to direct classification and preservation of known values. The first-sentence heuristic can abstain on indirect, later or unsupported expressions. Fresh bilingual evaluation and independent review remain open. This replay did not write to live Odoo or send messages.
