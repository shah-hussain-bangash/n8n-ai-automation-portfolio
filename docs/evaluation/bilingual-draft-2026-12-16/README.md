# Bilingual lead draft regression

The inactive lead workflow now supplies a fixed Arabic acknowledgement when an Arabic enquiry yields a missing, malformed or predominantly non-Arabic draft in either channel. The guard counts letters by Unicode script, so an Arabic reply can still contain English project names. English drafts with missing channels still fail closed. The fallback leaves the existing approval route in place and makes no booking, payment or availability claims.

Six synthetic enquiries were authored after the prior evaluation. They cover purchase, rental and attempts to force booking or payment claims, with three enquiries in each language. The paired run used the same inputs, Qwen2.5-0.5B-Instruct weights, llama.cpp build and decoding settings for both versions. This is a small, author-designed test set.

## Paired run with the fallback

| Automated measure | PR #13 baseline | Revised prompt and guard |
| --- | ---: | ---: |
| Structurally valid draft pairs after validation | 5/6 | 6/6 |
| Both drafts contain Arabic script for Arabic enquiries | 0/3 | 3/3 |
| Arabic fallback used | 0/3 | 3/3 |
| Valid classification responses | 6/6 | 6/6 |
| Expected classification facts matched | 14/24 | 14/24 |
| Full automated case passes | 0/6 | 0/6 |

Manual inspection found all three final English pairs used the agency's voice. The raw candidate still drafted in English on all three Arabic cases. The final workflow replaced both channels with Arabic acknowledgements in every one of those cases. The original workflow asserted that a reservation and payment had occurred in the Arabic instructions test. The final drafts deferred the enquiry to the team. The fallback intentionally supplies a generic acknowledgement, so it does not answer property-specific questions.

The earlier prompt-only test produced 5/6 structurally valid pairs and 0/3 Arabic pairs. Its baseline produced 4/6 structurally valid pairs and 1/3 Arabic pairs. The later baseline varied despite the pinned model and generation settings. The recorded runs describe the observed outputs. The fallback itself is deterministic for a given enquiry and response.

Median classification-plus-draft inference time was 2.61 seconds for the baseline and 2.43 seconds for the guarded candidate on the same CI run. This small CPU sample included no paid model calls and does not estimate hosted API latency or cost.

## Evidence and reproduction

| Experiment | Baseline | Candidate |
| --- | --- | --- |
| [Prompt only](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49745002237) | [Responses](fresh-baseline-responses.json) · [Report](fresh-baseline-report.json) | [Responses](fresh-candidate-responses.json) · [Report](fresh-candidate-report.json) |
| [Prompt and guard](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49745581909) | [Responses](guard-baseline-responses.json) · [Report](guard-baseline-report.json) | [Responses](guard-candidate-responses.json) · [Report](guard-candidate-report.json) |

The [six cases](../lead-bilingual-fresh-cases.json) run against [the pinned baseline](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/b066e73e1955fa9029914a2e1bcfe86c31a9a800) and [the guarded revision](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/41c3a6bc75895b31fcdf29942766943534fa0942). Both guarded-run scorecards reproduced byte for byte from the captured responses and each revision's validator. The final candidate's report records `draft_source: arabic_template` where the guard supplied the output. Raw response files contain the model outputs before validation.

The script check is a language heuristic. It does not assess Arabic fluency, unsupported claims in a structurally valid response, or provider outages. Independent review, configured GPT-4o and connected customer delivery remain outside the evidence.
