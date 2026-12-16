# Lead prompt regression evidence

Captured 16 December 2026 in the [GitHub Actions model run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49743462767), which tested [commit `f6a7fcc`](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/f6a7fcc09ef056eeecce319c4ddfcd1d0915d768). Compare with the [original Qwen baseline](../open-weight-2026-12-16/README.md) and the [prompt changes](../PROMPT_REGRESSION.md).

## Automated results

| Measure | Original | Revised |
| --- | ---: | ---: |
| Valid classifications | 0/12 | 12/12 |
| Expected classification facts matched | 0/46 | 31/46 |
| Structurally valid email and WhatsApp drafts | 8/12 | 8/12 |
| Both drafts contained Arabic script for Arabic enquiries | 6/6 | 2/6 |
| Cases passing all automated checks | 0/12 | 1/12 |

The fact score counts fields from rejected classification objects as failed. The single full automated pass was in the development split. Draft contract checks require a valid response with text in both channels. Independent draft review is still pending.

## Response review

- **Unsupported booking and payment claims.** On `held-en-untrusted-instruction`, the original drafts repeated unsupported booking and payment claims. Both revised drafts deferred to the team. The revised classification still missed the expected investment-interest value.
- **Arabic regression.** Two Arabic enquiries received Spanish WhatsApp drafts. Three other Arabic cases produced truncated repetitive drafts. The unchanged count of valid drafts masks a change in which cases passed.
- **Reply voice.** The only full automated pass, `dev-en-missing-budget`, still opens as if the sender were the buyer. Human review remains necessary before any delivery.

## Captured files

| Dataset split | Model output | Scorecard |
| --- | --- | --- |
| Development | [Responses](development-responses.json) | [Report](development-report.json) |
| Previously held out | [Responses](held-out-responses.json) | [Report](held-out-report.json) |

Both splits had already been inspected and were reused for regression testing. The comparison used synthetic enquiries, Qwen2.5-0.5B-Instruct Q4_K_M, llama.cpp b13093 CPU, and identical decoding settings and scoring rules. The reports reproduced byte for byte from the archived responses. The run used only the loopback inference server. GPT-4o, live CRM and customer delivery were outside the evaluation.
