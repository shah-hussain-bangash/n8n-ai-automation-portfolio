# CI security hardening — 2026-12-30

## Verified configuration remediation

All 19 previously recorded floating `actions/setup-node@v4` references now pin the official [v7.2.0 release](https://github.com/actions/setup-node/releases/tag/v7.2.0) commit `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` (action metadata declares Node 24). The workflow Node and n8n versions were left unchanged. The checker now rejects every literal unpinned external action reference, including previously exempted files. This is a narrow static lint, not full workflow-security analysis.

- [Canary](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52722837490): 37 local fixtures, 8 native checks, 25 assertions passed.
- [Hosted integrity gate](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52722981723): 14 regression tests passed, 28 CI workflow control checks passed, zero floating action references, 42 catalog projects and 63 inactive exports reconciled.
- Bulk migration commit: `874e26a3f8b0f728cb54a3935f9b48e260b47dd5`. The remaining 18 rehearsal jobs were still running when this evidence snapshot was taken; their final results are not asserted here.

## Runtime security assessment — NOT PASSED

[Dependency review run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52722981786) produced a valid npm advisory report for a fresh lockfile resolution of n8n 2.50.6 without executing lifecycle scripts. npm audit returned exit 1; the job correctly failed.

| Severity | npm vulnerability entries |
|---|---:|
| Low | 4 |
| Moderate | 50 |
| High | 87 |
| Critical | 32 |
| Total | 173 |

The report counts package vulnerability entries as npm classifies them, not unique CVEs or validated exploit paths. The graph is not a previously installed tree, official image scan, or production inventory. Full audit and lockfile are retained as seven-day Actions artifacts. The successful canary also reported npm deprecation warnings and lifecycle script notices; its logs indicated the n8n npm distribution is deprecated since v3. These warnings need independent review, not automatic approval. No automated dependency fixes or runtime upgrades were applied.

## Next action

Review affected dependency paths and official supported runtime distribution; compare candidates in isolation, assess image/dependency advisories, and rerun representative native contracts before any migration. Production remains unchanged and security acceptance is not established.

[Machine-readable evidence](evidence/2026-12-30/ci-security-hardening.json)
