# Inactive SEO raw-report measurement candidate

A credential-free offline candidate for Project 34, addressing selected gaps in **SEO - GA4 Analytics Audit** and **SEO - Google Search Console Audit**. It is independently authored, not an export or modification of either cloud source.

## Trigger, inputs and workflow

Manual trigger → synthetic report batch → validate and compare reported scopes. The included fixture creates ten separate response envelopes (five scopes × two adjacent inclusive 28-day windows). Each has HTTP status, supplied manifest (period, dates, property, timezone, dimensions, filter, final/coverage, offset/limit), and a provider-shaped body. Each period is a separate report: a mixed dateRange dimension is deliberately rejected. The fixed dates and fixture property labels are invented, not production results.

| Scope | Output |
| --- | --- |
| GA4 property | One no-dimension aggregate row per period; sessions, users, views, engaged sessions, rate and duration retained independently. |
| GA4 Organic Search | One channel-filtered row per period with exact Organic Search identity. |
| GA4 landing pages | Reported sample only; returned count and truncation flag, never property totals. |
| GSC property | One separate byProperty aggregate; clicks, impressions, CTR and position. |
| GSC query/page | ByPage reported sample; exact pair comparisons and unobserved prior pairs, never confirmed lost rank. |

Each aggregate comparison requires valid current and previous responses; a prior zero produces null relative change. Missing, no report rows, invalid, incomplete and unavailable are distinct. HTTP errors, provider error bodies, mismatched dates/scope, malformed numbers, duplicate identities, and flagged GA4 limitations cannot become zero totals. GA4 users, rates and averages are never summed across channel or date rows. No assertion that clicks equal sessions.

## Setup and verification

Import [workflow.json](workflow.json) in a disposable n8n environment and keep inactive. No credentials, provider nodes, webhook, schedule, external requests, storage or notifications. The embedded synthetic batch is the only data source. To reproduce the exact exported Code-node logic locally, run:

```sh
node test-fixtures.mjs
```

The test harness uses mocked n8n input and checks the seeded synthetic envelopes plus altered cases. [Recorded evidence](../../../docs/evidence/2026-12-30/seo-raw-report-candidate.json) documents 37/37 local checks and the workflow SHA-256. Native candidate import/execution, actual API response compatibility and connected read-only acceptance are not established.

## Boundaries

The manifest is a supplied fixture contract, not authenticated metadata or proof of actual response dates, property, timezone, query filters, finality or completeness. JSON bodies resemble selected provider report shapes, not a full provider schema. Strict synthetic labels, simple fixture URLs/paths, fixed dimensions and ordered headers deliberately restrict the candidate. GSC pagination and coverage are not implemented; GA4 landing pagination is not implemented; partial sample rows remain samples. GSC position deltas compare observed sample pairs, not actual rank movements. No conversion/key event metrics, CRM outcomes, seven-day/day comparison, provider requests, website modifications or SEO uplift are claimed. Before any real integration, independently verify exact requests, authorized property mappings, timezones, data availability, metric semantics, privacy/quotas and pagination against current provider documentation and returned data. Keep production unchanged until separate acceptance and authorization.
