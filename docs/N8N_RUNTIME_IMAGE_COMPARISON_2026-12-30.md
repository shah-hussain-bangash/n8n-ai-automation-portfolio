# Official n8n runtime comparison — 2026-12-30

## Results

The official n8n 2.50.6 and 3.7.7 linux/amd64 images were scanned using the same checksum-verified Trivy 0.77.0 binary and advisory database snapshot. Both image scans covered OS and language packages; reported rows are scanner findings, not unique CVEs or proven exploitable paths.

| Severity | Baseline 2.50.6 | Candidate 3.7.7 |
|---|---:|---:|
| Critical | 3 | 0 |
| High | 82 | 6 |
| Medium | 107 | 14 |
| Low | 28 | 3 |
| Unknown | 0 | 0 |
| Total | 220 | 23 |

89.5% fewer reported findings on the candidate (197 fewer rows). The high/critical advisory gate **failed** because six high-severity findings remain. These image findings are not directly comparable to the earlier npm audit of a freshly resolved package graph. No automatic dependency fixes or production migration were performed.

## Native contract

The candidate image `n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9` is exactly the scanned digest. It passed eight checks (inactive workflow round trip and seven execution fixtures) and 25 terminal assertions for the existing raw-report candidate, using disposable SQLite, `--network none`, a non-root UID, dropped capabilities, and no production connections. One representative contract does not establish full portfolio compatibility.

The previous CI pinning change now has 19/19 successful rehearsal runs (canary plus all 18 follow-up runs). The portfolio integrity gate passed again.

[Hosted image comparison and native evidence](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52723698229) · [Machine-readable evidence](evidence/2026-12-30/n8n-official-runtime-image-comparison.json)

## Decision

Keep the baseline CI workflows unchanged pending review. Investigate the remaining six high-severity findings by dependency path, fix availability, affected functionality and deployment exposure. Rehearse additional representative candidate contracts before any broader migration. Production and security acceptance remain unverified.
