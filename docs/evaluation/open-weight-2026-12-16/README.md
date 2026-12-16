# Open-weight baseline evidence

The GitHub-hosted CPU run used Qwen2.5-0.5B-Instruct Q4_K_M and llama.cpp b13093 at commit `9c60a9561cc26e674012d1998b364d00aaa0d79e`. The prepared inputs were synthetic. The downloaded Actions ZIP matched its published SHA-256 `989f325b2597af35b6e58acaff09ef64109a16ec7f1f02107f040ef3944c49c5`.

| File | Scope |
| --- | --- |
| [Development scorecard](development-report.json) | Original evaluator output for six cases |
| [Held-out scorecard](held-out-report.json) | Original evaluator output for six cases |
| [Development responses](development-responses.json) | One model-generated, unverified phone number was removed. Rescoring reproduced the original scorecard byte for byte. |
| [Held-out responses](held-out-responses.json) | Original model responses for six cases |

The original development response file SHA-256 was `8468db4283f85654cae3c7758cb015c6a1b6820041ba6c003bf900f9a3b94ee7`. Confidence in the draft language and factual safety requires a reviewer. [Findings](../OPEN_WEIGHT_BASELINE.md#results) · [Source run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49741234780)
