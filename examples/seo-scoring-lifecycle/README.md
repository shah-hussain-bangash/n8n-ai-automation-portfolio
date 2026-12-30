# Offline SEO Scoring and Issue Lifecycle

A standalone illustrative classifier for comparing synthetic audit snapshots and prioritizing issue changes, complementary to the [audit orchestration rehearsal](../seo-audit-orchestration-rehearsal/README.md).

## Source review

A separate unpublished callable scoring and change-detection design was observed in the source editor on 29 December 2026. Its documented architecture describes deterministic category scoring, exclusion of unavailable categories, severity and issue identifiers, previous-run comparison and anomaly checks. The execution history displayed no saved executions; original source JSON was not obtained. This documentation describes the observed design, not verified deployed logic.

## Trigger, inputs, steps and outputs

Manual trigger with no schedule. Optional Code-node input: `siteId` beginning with `fixture-`, `current` and `previous` snapshots. Each snapshot contains `categories`, with category entries having `status: "ok"`, `complete: true`, supplied 0–100 `score`, and normalized `issues` (HTTPS `.invalid` URL, issue type, P0–P4 severity). Optional `metrics` provide synthetic clicks and impressions.

- Validate category status, score, complete-coverage assertion and issue identity. A malformed/duplicate issue invalidates the affected category.
- Compute weighted mean of eligible scores and disclose the represented weight. Example weights: technical 25, indexability 20, on-page 15, performance 15, search visibility 10, content 10, conversion 5. All unavailable categories yield null, not zero. Compare scores only when eligible categories match.
- Compare stable issue keys across snapshots and distinguish newly observed, existing, improved, worsened, baseline unavailable, not rechecked, and resolved **only in a complete fixture**. P0 has highest severity. This assumes an equivalent complete inspection scope; real implementations must verify URL coverage independently.
- Identify click drops greater than 25% and impression drops greater than 30% as review signals only. Missing or zero prior baselines are not comparable.

Output: category status, score coverage, score delta where comparable, lifecycle changes and metric review flags. No storage, notifications or provider calls. This example accepts already supplied scores/severities; it does not derive them from raw findings, track occurrences/reopen history, or implement all documented anomaly types. Weights and thresholds are example design parameters; they are not objective SEO grades or verified deployed logic.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. It has manual and Code nodes only and is independently authored, not a direct source export. Use only synthetic fixtures. Without input it reports no coverage. Run `node test-fixtures.mjs` to execute the actual Code-node text with mocked input. [Validation](validation.json) records 14 passing local checks including unavailable/incomplete coverage, issue identity, severity transitions, thresholds and prevention of false resolution. Connected execution and source equivalence remain unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: missing coverage retains prior issue as not rechecked. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

### Supplemental raw crawl reference

[Independent offline Python reference](../technical-seo-fixtures/crawl-reference/README.md) parses supplied sitemap XML and HTML and flags response, canonical and robots issues. [35/35 local and hosted cases](../../docs/evidence/2026-12-29/technical-crawl-reference.json) passed. It does not modify this inactive workflow or establish live crawl or Google indexing evidence.

## Cloud source-control review — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-scoring-source-controls.json) · [Synthetic predicate reproduction](source-predicate-regression.mjs). The unpublished cloud workflow's two code nodes and history were inspected. Nine local cases reproduce selected visible predicates: 100 at only 10% weighted coverage, GSC/GA4 baseline defaults when data is missing, duplicate penalties, absence-based resolution without a recheck gate, inclusive click threshold, poor-performance count, and post-score P0 escalation (plus null for unavailable coverage). The existing independent fixture instead validates completeness and equivalent coverage before marking resolved and reports represented weight. Run `node source-predicate-regression.mjs`. This is not a cloud export, native execution or live SEO score. Confirm exact source revision, history, coverage, metric semantics and P0 policy before activation.

## Inactive evidence-based scoring and lifecycle candidate — 30 December 2026

[Candidate and setup](evidence-lifecycle-candidate/README.md) · [40/40 verified local checks](../../docs/evidence/2026-12-30/seo-evidence-lifecycle-candidate.json). Explicit check plan, unique evidence observations, fixed penalties, complete coverage gate, critical issue precedence, equivalent-scope explicit recheck, supplied reopened history and matched metric windows. No live site scores or production changes. Native rehearsal is recorded below; connected acceptance remains pending.

[Native evidence-based scoring candidate](../../docs/evidence/2026-12-30/seo-evidence-lifecycle-native-n8n.json): 13/13 isolated native checks (original inactive import plus twelve executions), 54 terminal assertions. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52703583392). No actual site scores, historical persistence or connected acceptance.
