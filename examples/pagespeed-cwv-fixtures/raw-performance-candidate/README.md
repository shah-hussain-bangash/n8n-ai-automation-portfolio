# Inactive SEO PageSpeed raw evidence candidate

Independent Project 36 follow-up for **SEO - PageSpeed & Core Web Vitals Audit**. Extends the existing normalized demonstration with a restricted PageSpeed-shaped response adapter and explicit URL-device coverage. Not an export or modification of the original cloud workflow.

## Trigger, inputs, and steps

Manual fixture trigger → synthetic performance evidence → reconcile URL-device performance coverage.

- Fixed reserved HTTPS fixture origin; positive integer caps at daily 4, weekly 10, monthly 25; typed enabled flag. Deduplicate and bound targets, plan mobile and desktop separately, never emit a fallback request or make a network call.
- Supply synthetic response envelopes with exact request ID, URL, device, HTTP status, response body, and the field metadata contract. Unexpected, duplicate or mismatched responses cannot become successful measurements.
- Inspect a limited subset of Lighthouse-shaped `lighthouseResult`: exact requested/final URL and form factor, performance score from 0–1, LCP/FCP/TBT/Speed Index in milliseconds and unitless CLS. Preserve zero values; flag invalid/missing numeric values, units, redirects and runtime errors. Diagnostics are review prompts, not field classifications.
- Separately inspect `loadingExperience` (exact URL) and `originLoadingExperience` (exact origin) using LCP/INP/CLS percentile values. Fixture contract explicitly supplies device, 75th percentile, 28-day marker and CLS integer scale 100; conversion is a fixture assumption to validate on real responses. A complete three-metric URL field assessment alone can return pass/needs improvement/poor; origin field cannot stand in for URL field. Lab TBT never substitutes for INP.

Thresholds follow [Web Vitals methodology](https://web.dev/articles/defining-core-web-vitals-thresholds) (75th percentile): LCP good ≤2500 ms, poor >4000 ms; INP good ≤200 ms, poor >500 ms; CLS good ≤0.1, poor >0.25. [PageSpeed Insights documentation](https://developers.google.com/speed/docs/insights/v5/about) distinguishes field and simulated lab evidence; its [response reference](https://developers.google.com/speed/docs/insights/v5/reference/pagespeedapi/runpagespeed) and [Google codelab](https://developers.google.com/codelabs/chrome-web-vitals-psi-crux) describe URL/origin field objects and percentile reporting. This candidate accepts only a constrained synthetic subset, not the full API contract.

## Outputs

Per-pair status, separate lab/URL field/origin field measurements and missing/invalid state, explicit page-level assessment, diagnostic review tags, expected/observed/complete/partial/unavailable pair counts, rejects, duplicates and deferred targets. Batch coverage is complete only if every selected pair has complete lab and URL field evidence and no rejected/deferred targets or response conflicts. Complete coverage is not an all-page CWV pass. No page is labelled passed from a partial or origin-only field report. All outputs are review-only.

## Setup and verification

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. Manual and Code nodes only, no credentials, provider API calls, live URLs, schedules, storage, notifications, or website edits.

```sh
node test-fixtures.mjs
```

The harness executes the exact exported seed and terminal Code-node text using mocked n8n input. [Sanitized report](../../../docs/evidence/2026-12-30/seo-raw-performance-candidate.json) records 41/41 passing local tests and the workflow fingerprint. Native candidate execution is recorded below; connected acceptance remains pending.

## Limits

The request plan is offline; the field metadata (including period, device, percentile and unit scaling) is supplied rather than independently verified. Strict simple-path fixture scope excludes many real URLs. Actual response schema, redirects, collection windows/availability, URL vs origin fallback, provider quotas, retry policy, version drift, diagnosis and real mobile performance require separate acceptance. Lab review tags are illustrative; no automatic optimization, actual CWV pass, ranking or traffic uplift is asserted.

## Native n8n rehearsal — 30 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-raw-performance-native-n8n.json) · [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52702025461). Disposable n8n 2.50.6 passed **13/13 checks**: one inactive original round-trip import and twelve terminal executions with 55 assertions. Eleven temporary variants change only the synthetic seed, preserving the exact terminal Code node and graph. The source fingerprint matches the 41 local tests. No provider calls or production changes. Runtime dependency warnings observed; not a security audit.

Reproduce from repository root with `python3 scripts/check_raw_performance_runtime.py` in disposable n8n 2.50.6; `--preflight` only prepares variants without native execution.
