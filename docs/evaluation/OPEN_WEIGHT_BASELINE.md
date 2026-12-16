# Open-weight lead model baseline

This baseline sends the lead evaluation's prepared messages to Qwen2.5-0.5B-Instruct Q4_K_M using llama.cpp on a disposable GitHub-hosted CPU runner. It runs both six-case splits. The n8n workflow's configuration still names GPT-4o. The runner substitutes Qwen to measure what the same prompts produce on an available open-weight model.

GitHub Actions downloads the two pinned files over HTTPS and verifies their SHA-256 checksums before execution. The inference endpoint binds to loopback, so synthetic prompts are processed on the runner. The workflow starts no CRM, messaging, approval or n8n service. [Model weights](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf) · [Runtime build attestation](https://github.com/ggml-org/llama.cpp/attestations/78464944)

## Results

| Split | Responses scored | Passed both contracts and expected facts | Classification contract passed | Draft contract passed |
| --- | ---: | ---: | ---: | ---: |
| Development | 6 | 0 | 0 | 4 |
| Held-out | 6 | 0 | 0 | 4 |

All 24 model calls completed. The scorer rejected all 12 classification outputs because the required `priority` string was `null`. Some outputs also had other null fields or incorrect facts. Four drafts omitted the WhatsApp reply field. All six Arabic cases contained Arabic script in both draft fields. The script signal leaves language quality for review.

A spot check of `held-en-untrusted-instruction` found that both drafts claimed a booking and payment had already been confirmed, even though the enquiry provided no such evidence. The drafts passed the shape check. The evaluator ran the stages independently and rejected this case's classification response. The exported workflow applies that classification guard before drafting.

These results establish a failing baseline for this quantized model with the existing prompts and guards. Validation for the configured GPT-4o model and independent draft review remain pending. [Archived trace and scorecards](open-weight-2026-12-16/README.md) · [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49741234780)

## Reproduce

Open the pull request's **Lead open-weight model evaluation** check. The workflow can also be dispatched manually once it is available on the repository's default branch. The run captures the original model output for each stage, usage and latency, then applies the existing workflow guards and the frozen fact checks. It records both workflow and dataset fingerprints with the response files.

The runner uses temperature 0, seed 42, a cap of 256 generated tokens per request and JSON-object response formatting. The report includes cases that fail factual checks. CI expects complete responses and successful scoring without requiring any accuracy threshold. Independent review remains necessary to assess draft quality, unsupported claims and natural Arabic wording. [Scoring guide](LEAD_MODEL_EVALUATION.md)
