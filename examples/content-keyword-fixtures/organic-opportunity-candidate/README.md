# Inactive SEO organic opportunity review candidate

Independent, credential-free Project 33 follow-up for **SEO - Content & Keyword Audit**. It complements the [raw-report measurement candidate](../../analytics-audit-comparison/raw-report-candidate/README.md) and prior normalized example, without changing either cloud source or claiming original export equivalence.

## Purpose, trigger and inputs

Manual fixture trigger → synthetic opportunity evidence → prioritize observed organic opportunities. No external integrations. The seed supplies fictional exact query/page rows from two separate adjacent inclusive 28-day periods and normalized content observations.

- GSC envelopes explicitly identify period, dates, fixture property, timezone, web search, all countries/devices, finality, row limit and reported-sample scope. Reject malformed or duplicate exact query-page identities and inconsistent CTR units. Missing, unavailable, invalid and empty are not zero performance.
- Content rows carry full/partial/unavailable extraction, optional word count, language, title/CTA observations, and optional synthetic claim inventory with unique identifiers, kind and evidence state. Word-count and metadata review requires full supplied extraction; unavailable evidence is not thin content. Even a supplied reference or disclaimer does not verify an investment claim.
- Queue limit is a typed integer from 1–100. Inputs have bounded row, content and claim counts and a narrow synthetic URL scope.

## Output and ordering

| Priority | Review signal |
| --- | --- |
| 1 | At least 100 reported impressions, zero clicks and average position up to 20. |
| 2 | Exact pair observed in both valid samples, prior clicks at least five and at least 25% observed relative click decline. |
| 3 | At least 100 impressions, CTR below 2% and average position up to 20. |
| 4 | At least 100 impressions and average position 4–10. |
| 5 | Other flagged cases (including position 11–20, worse-position low CTR/zero clicks, or matched position decline of at least three). |

Sort by priority, then reported impressions and exact pair identity. CTR recomputed from clicks/impressions with positive denominator; zero prior clicks gives null relative change. Current-only or prior-only sample rows are unobserved in the other sample, not proven new/lost ranking. Separate page queue uses the top observed query-page pair, never summed pair traffic as page or property totals. Preserve all detected exact-query multi-page overlap outside the capped queue as a possible overlap review, not proof of negative competition. Unicode queries are retained as supplied. Content and claim review is independent of GSC status.

All outputs and actions are human-review suggestions only. The thresholds and tiers are illustrative policy decisions and not universal CTR benchmarks, recovery forecasts, real commercial-value estimates, or instructions to change content automatically.

## Setup and verification

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. Manual and Code nodes only; no credentials, schedule, provider calls, webhook, AI, database, notifications, editing or publishing. The workflow contains a synthetic batch.

```sh
node test-fixtures.mjs
```

The harness executes the exact exported seed and terminal Code-node text with mocked n8n input. [Verification evidence](../../../docs/evidence/2026-12-30/seo-organic-opportunity-candidate.json) records 39/39 local checks and the workflow fingerprint. Native execution is recorded below; connected provider acceptance remains pending.

## Limitations

Supplied manifests do not authenticate actual Search Console scope, dates, finality, privacy filtering or coverage. No pagination, actual content retrieval, language segmentation, full-text similarity, claim substantiation, search intent validation, conversion attribution, Google indexing or effect on traffic is verified. Real review requires live authorized data, independently confirmed claim sources, manual content/CTA inspection, and post-change comparison with consistent reporting scopes. No actual website, data, production workflow or schedule has changed.

## Native n8n rehearsal — 30 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-organic-opportunity-native-n8n.json) · [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52699751213). Disposable n8n 2.50.6 passed **13/13 checks**, comprising one inactive original round-trip import and twelve terminal executions with 53 assertions. Eleven temporary variants change only the synthetic seed, preserving the exact terminal Code node and graph. The source fingerprint matches the 39 local tests. No provider calls or production changes. Dependency warnings observed; not a security audit.

Reproduce from the repository root with `python3 scripts/check_organic_opportunity_runtime.py` in disposable n8n 2.50.6; `--preflight` only prepares variants without native execution.
