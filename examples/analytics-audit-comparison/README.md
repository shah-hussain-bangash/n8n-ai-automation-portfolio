# Offline Search and Analytics Audit Comparison

One shared illustrative analysis layer, complementing the existing [GA4 daily collector](../../workflows/14-ga4-daily-collector/README.md), [GSC daily collector](../../workflows/15-gsc-daily-collector/README.md), [multi-site traffic monitor](../../workflows/24-multi-site-traffic-monitoring/README.md) and [keyword opportunities example](../content-keyword-fixtures/README.md). It does not duplicate their retrieval or storage integrations.

## Source review

Two separate unpublished callable source audit designs were observed on 29 December 2026. The search audit describes current and previous 28-day query/page reports, ranking movement, opportunities and new/unobserved rows. The analytics audit describes summary and landing-page reports, engagement findings and downstream comparison against prior runs. Both describe read-only provider access and explicitly distinguish API failure from zero data. Their execution histories displayed no saved executions. Original source exports were not obtained. The observable designs do not establish live behavior.

## Trigger, inputs, steps and outputs

Manual trigger, no network calls. Optional Code-node input:

- `endDate`: explicitly selected latest complete **fixture** day (default fixed 2026-12-28).
- `gsc.current` and `gsc.previous`: normalized response objects with status `ok` and synthetic rows (query, page, clicks, impressions, position), or status `error`.
- `ga4.summary`: normalized summary with status `ok`, sessions and engagedSessions, or `empty`/`error`.
- `ga4.landingPages`: normalized response with status `ok`, synthetic landing-page rows with sessions and engagedSessions, or `error`. All URL fields must be HTTPS `.invalid` fixtures.

Build exact adjacent 28-day calendar labels, validate and match observed query-page pairs, calculate reported-row totals, impression-weighted position, CTR and comparable-period changes. Return observed additions/absences and matched movement without treating missing rows as proof of keyword disappearance. Missing, empty, malformed and provider-error states are distinct. Duplicate normalized query-page rows invalidate the comparison rather than inflate totals.

Validate the GA4 summary independently of landing-page results, compute engagement rate only with a positive denominator, and sort up to 20 fixture landing pages by sessions. Do not derive property-wide unique users or totals from landing pages. Output is one synthetic report; no storage or messaging.

## Limits and setup

This independently authored inactive example is not either original source export. It does not query APIs, validate that supplied data actually corresponds to the date labels, guarantee exhaustive Search Console rows, prove ranking loss, or compare GA4 against a persisted prior run. GSC subtotals are **reported query/page rows**, not property-wide totals. GA4 conversion/user metrics from the source design are not implemented here. In connected reporting, verify property timezones, complete-day availability, date filters, report dimensions, pagination, privacy thresholding and query coverage separately.

Import [workflow.json](workflow.json) into a disposable n8n instance and keep inactive. The only integrations are manual and Code nodes. Without fixture input, the report displays not-supplied statuses. Run `node test-fixtures.mjs` to execute the exported Code-node text with mocked n8n input. [Validation](validation.json) records 13 passing checks, including period boundaries, matching, invalid and unavailable states, engagement denominator handling and bounded landing rows. Source export verification and connected provider execution remain pending.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: matched synthetic search rows and GA4 summary with unavailable landing-page data. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Supplemental reporting reconciliation reference

[Reference implementation and tests](reconciliation-reference/README.md) validate supplied synthetic date/property/timezone contracts, report coverage and metric definitions, distinguish zero and missing data, identify query-page opportunities and report separately confirmed fictional CRM cohort outcomes. This is a separate local Python prototype and does not change the original inactive workflow or query providers.

[32/32 verified local and hosted cases](../../docs/evidence/2026-12-29/seo-reconciliation-reference.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52521322432). The synthetic reference passed supplied window, property, timezone, scope, coverage, zero/missing data, keyword opportunity and separate CRM cohort checks. No live analytics or source revision validation.

## Cloud GSC audit source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-gsc-source-controls.json) · [Synthetic predicate regression](gsc-source-predicate-regression.mjs). Run `node gsc-source-predicate-regression.mjs` for fourteen isolated cases. The source requests two 500-row query-page samples for adjacent 28-day periods; it checks current but not prior HTTP status. Prior errors can become zero subtotals, and absent sampled rows can be labeled lost. Seven-day and daily dates are prepared but no separate request was visible. Actual property scope, coverage, provider responses and source export remain unverified. No production modification.

## Cloud GA4 audit source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-ga4-source-controls.json) · [Synthetic regression](ga4-source-predicate-regression.mjs). Run `node ga4-source-predicate-regression.mjs` for fourteen isolated cases. Selected source sums two reporting periods across channel groups, sums rates and averages, does not return a separate organic subtotal and may mask landing failures. No native execution, actual analytics or production change; original export and connected acceptance remain open.

## Inactive raw-report measurement candidate — 30 December 2026

[Candidate and setup](raw-report-candidate/README.md) · [37/37 local Code-node checks](../../docs/evidence/2026-12-30/seo-raw-report-candidate.json). Separate period envelopes, property and Organic Search GA4 aggregates, separate GSC property totals and query/page samples; HTTP failures, missing rows, invalid scope and incomplete coverage do not silently become zero. Native candidate execution is now documented below; connected acceptance remains pending. This does not change the source workflows.

[Raw-report candidate native rehearsal](../../docs/evidence/2026-12-30/seo-raw-report-native-n8n.json): **8/8 checks, 25 terminal assertions** in disposable n8n 2.50.6, separate from the 37 local checks and prior normalized fixture rehearsal. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52697059959). No cloud provider or production acceptance.
