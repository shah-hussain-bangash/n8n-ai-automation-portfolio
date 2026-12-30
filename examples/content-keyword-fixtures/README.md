# Offline Content and Keyword Opportunities

An illustrative classification workflow for normalized content-quality evidence and synthetic search-performance rows. It complements rather than duplicates the [keyword ranking collector](../../workflows/18-keyword-ranking/README.md), which retrieves ranks.

## Source review

A separate unpublished callable source design showed content-quality checks followed by a deterministic keyword-opportunity engine using extracted content and Search Console data. Source notes describe quality signals, ranking bands, low-CTR opportunities, potential multi-page query overlap, and content-only degradation when Search Console data is missing. Its execution history displayed no saved executions. Original source JSON was not obtained; source behavior was not validated.

## Trigger, inputs, steps and outputs

A manual trigger starts synthetic defaults. Optional Code-node input: `pages` of normalized HTTPS `.invalid` page records, word counts and boolean review flags; optional `gsc` array of synthetic query, URL, clicks, impressions and average position rows.

The classifier preserves content-only output if GSC is absent, distinguishes empty and invalid GSC input, rejects malformed or duplicate query-page rows, computes CTR only with impressions, and categorizes review candidates. Output includes data state, rejected counts, normalized candidates, tags and per-page quality findings.

Illustrative thresholds: 250 words for short-content review, at least 100 impressions for quick-win or low-CTR review, CTR below 2%, and average-position bands greater than 3 through 10, greater than 10 through 20, greater than 20 through 30. These are configurable design choices in the code, not verified source settings or universal benchmarks. Multiple URLs for the same normalized query indicate **possible overlap for review**, not confirmed cannibalization; do not infer causality or merge pages solely on this signal. The example does not implement actual content extraction, similarity analysis, a scoring model or connected analytics.

## Setup and evidence

Import [workflow.json](workflow.json) into a disposable n8n instance and keep it inactive. This is a manually authored illustrative workflow, not a source export. It uses only manual and Code nodes; no credentials, schedule, network, AI or live integrations. Use synthetic input only.

Run `node test-fixtures.mjs` to evaluate the exact Code-node text with a mocked input helper. [Validation](validation.json) records nine passing local checks, including content-only mode, low CTR, position boundaries, zero impressions, duplicate rejection and possible overlap. Actual Search Console retrieval and production execution remain unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: high-impression low CTR and potential keyword overlap. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Supplemental analytics reconciliation reference (29 December 2026)

[32/32 verified synthetic Python cases](../../docs/evidence/2026-12-29/seo-reconciliation-reference.json) · [Reference implementation](../../examples/analytics-audit-comparison/reconciliation-reference/README.md). This separate analysis layer checks supplied date/property/timezone and coverage contracts, zero versus missing reports, query-page opportunities and synthetic CRM cohort counts. It does not execute this collector or modify its inactive export, verify live API data, or claim production traffic gains.

## Cloud content and keyword source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-content-keyword-source-controls.json) · [Synthetic predicate regression](source-predicate-regression.mjs). Run `node source-predicate-regression.mjs` for sixteen isolated cases. Selected source uses 300/600 word thresholds, ASCII intro signatures and limited extracted text. Disclaimer wording alone can suppress a claim indicator; sampled cannibalization is not confirmed negative competition and can disappear at the top-100 cap. No native execution, provider access, actual investment-claim validation or production change.

## Inactive organic opportunity review candidate — 30 December 2026

[Candidate and setup](organic-opportunity-candidate/README.md) · [39/39 verified local checks](../../docs/evidence/2026-12-30/seo-organic-opportunity-candidate.json). Explicit comparable-period reported samples, high-impression/low-CTR and observed decline priorities, exact Unicode pair identity, separate page queue and uncapped-within-input overlap findings, plus independent extraction/claim review. Thresholds are illustrative, no forecasts, provider calls or production changes. Native rehearsal is recorded below; connected acceptance remains pending.

[Native organic opportunity candidate](../../docs/evidence/2026-12-30/seo-organic-opportunity-native-n8n.json): 13/13 isolated native checks (one inactive import plus twelve executions), 53 terminal assertions. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52699751213). No actual traffic, content, claim or provider acceptance.
