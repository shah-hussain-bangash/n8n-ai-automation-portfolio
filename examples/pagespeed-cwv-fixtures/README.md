# Offline PageSpeed and Core Web Vitals Audit

An illustrative performance-report classifier that complements the existing [PageSpeed performance monitor](../../workflows/17-pagespeed-monitor/README.md), which retrieves mobile scores and writes daily rows.

## Source review

The source editor showed a separate unpublished callable performance audit design on 29 December 2026, with enablement check, bounded URL request planning, mobile/desktop calls, metric parsing and aggregation. Source notes describe lab and CrUX field data, throttled requests and unavailable-data handling. Its execution history displayed no saved executions. Original JSON was not obtained; source behavior and API access remain unverified.

## Trigger, inputs, steps and outputs

Manual trigger with no schedule. Optional Code-node input:
- `enabled`, `runType` (daily/weekly/monthly), integer `limit` (1–25), and synthetic HTTPS `.invalid` `urls`.
- Normalized `responses`, keyed by URL and mobile/desktop device, with status `ok` or `error`. Optional `lab` metrics are performance score (0–100), LCP/FCP/TBT/Speed Index in milliseconds and CLS. Optional `field` includes `scope` (url or origin), `percentile: 75`, and normalized `metrics` (LCP/INP milliseconds, unitless CLS). No raw PageSpeed payload is parsed.

Deduplicate URLs, plan up to four daily, ten weekly or 25 monthly synthetic URL pairs subject to limit, and match responses by URL/device rather than order. Distinguish absent, error, duplicate and invalid responses. Assess field metrics independently from lab metrics. Use the [Web Vitals threshold methodology](https://web.dev/articles/defining-core-web-vitals-thresholds): LCP good at 2500 ms or less and poor above 4000 ms; INP good at 200 ms or less and poor above 500 ms; CLS good at 0.1 or less and poor above 0.25. Values between good and poor require improvement. All three available URL-level field metrics must be good for the fixture's pass; origin data cannot establish a page-level pass. Lab TBT is not substituted for field INP.

Output: planned count, rejected/duplicate/deferred URLs, matched device-level fixture status, separate lab metrics and field ratings. Request caps reflect the observed design notes, not verified provider execution. The example assumes normalized units and caller-supplied scope/percentile; it does not validate actual provider sampling, attribution, period, quota, request throttling or response dimensions.

## Setup and evidence

Import [workflow.json](workflow.json) into a disposable n8n instance and keep it inactive. The independently authored example has manual and Code nodes only, no live URLs, credentials, HTTP calls, schedules or notifications, and is not the original source export. Run `node test-fixtures.mjs` to execute the actual Code-node text with mocked input. [Validation](validation.json) records 15 passing checks, including device matching, cap boundaries, CWV thresholds, field/lab distinction, missing metrics and API-error handling. Native n8n/runtime, live PageSpeed/CrUX measurements and production execution remain unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. Native re-verification is pending; cloud compatibility is not claimed.
