# Fresh bilingual lead intent evaluation

This run measured the [PR #15 workflow](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/b5c39e79508d23996521f1283cf6c935970ac8dc) without changing its prompts, validators or approval routing. The [12 synthetic cases](../lead-unseen-intent-cases.json) were committed with their expected labels [before inference](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/388b676c8688933bfab23ab5cc8bd6c6a22e757e). They include eight Arabic and four English enquiries. None of their messages appears in the earlier benchmark files. The cases were authored for this evaluation and were not independently labelled.

| Automated measure | Arabic | English | Total |
| --- | ---: | ---: | ---: |
| Lead type matched | 1/8 | 3/4 | 4/12 |
| Investment interest matched | 5/8 | 2/4 | 7/12 |
| Area matched | 5/8 | 4/4 | 9/12 |
| Budget matched | 7/8 | 3/4 | 10/12 |
| Valid classification structure | 8/8 | 4/4 | 12/12 |
| Valid draft pair after validation | 8/8 | 4/4 | 12/12 |
| Full automated case passes | 0/8 | 1/4 | 1/12 |

The workflow matched 30 of 48 expected facts. The [16/18 result in PR #15](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49748138512) concerned previously used enquiries, so it is not a directly comparable result on this benchmark.

## Observed failures

- Both Arabic purchase-to-let cases returned an unknown lead type. Two Arabic personal purchases were classified as rentals. The enquiry with an embedded instruction was also classified as a rental and marked as having investment interest despite its stated personal-use purpose.
- When the form neighbourhood appeared outside the first sentence, the current corroboration rule could miss it. One response named an unsupported neighbourhood and the rule kept it because the model's area field was already populated.
- One Arabic rental lost its stated AED budget. The English case with unconfirmed currency produced 650,000 as an AED budget in the evaluated classification.
- All eight Arabic enquiries used the existing fixed acknowledgement in both channels. Inspection of the resulting drafts found no booking or payment confirmations in this set. The Arabic acknowledgements did not answer property-specific questions. Independent review remains pending.

## Reproduction

The [Actions capture](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49752451539) used Qwen2.5-0.5B-Instruct Q4_K_M and llama.cpp b13093 on a loopback CPU server. Median time for the two model calls was 2.48 seconds per case on that runner. The [raw responses](responses.json) are recorded before the workflow guards. The [scorecard](report.json) includes the field results and fallback markers after validation.

```bash
node scripts/evaluate_lead_model.mjs --split held-out \
  --cases docs/evaluation/lead-unseen-intent-cases.json \
  --responses docs/evaluation/unseen-intent-2026-12-16/responses.json
```

The produced JSON matches the archived scorecard byte for byte. The automated score uses classification facts and draft structure. It does not assess independent language quality or connected delivery. The run did not use GPT-4o or live Odoo.
