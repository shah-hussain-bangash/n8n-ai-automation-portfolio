# Open-weight lead model baseline

This baseline sends the lead evaluation's prepared messages to Qwen2.5-0.5B-Instruct Q4_K_M using llama.cpp on a disposable GitHub-hosted CPU runner. It runs both six-case splits. The n8n workflow's configuration still names GPT-4o. The runner substitutes Qwen to measure what the same prompts produce on an available open-weight model.

GitHub Actions downloads the two pinned files over HTTPS and verifies their SHA-256 checksums before execution. The inference endpoint binds to loopback, so synthetic prompts are processed on the runner. The workflow starts no CRM, messaging, approval or n8n service. [Model weights](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf) · [Runtime build attestation](https://github.com/ggml-org/llama.cpp/attestations/78464944)

## Reproduce

Open the pull request's **Lead open-weight model evaluation** check. The workflow can also be dispatched manually once it is available on the repository's default branch. The run captures the original model output for each stage, usage and latency, then applies the existing workflow guards and the frozen fact checks. It records both workflow and dataset fingerprints with the response files.

The runner uses temperature 0, seed 42, a cap of 256 generated tokens per request and JSON-object response formatting. The report includes cases that fail factual checks. CI expects complete responses and successful scoring without requiring any accuracy threshold. Independent review remains necessary to assess draft quality, unsupported claims and natural Arabic wording. [Scoring guide](LEAD_MODEL_EVALUATION.md)
