# Offline Technical SEO Findings

A fixture-based technical audit classification example, separate from traffic collection and basic uptime checks.

## Source review

The source editor showed a separate unpublished callable workflow that expands a crawl list, fetches pages, evaluates technical checks and aggregates findings. Notes described GET-only retrieval without following redirects, deterministic status, indexability, URL, metadata and structured-data checks, and informational header checks. Execution history displayed no saved executions. Original source JSON was not obtained; the visible design is not evidence of working live fetch, parsing, retry or severity logic.

## Trigger, inputs, steps, output

Manual trigger with synthetic defaults. Optional Code-node input contains `pages`, a list of normalized response fixtures with `.invalid` URLs and observed HTTP status; optional booleans cover robots permission, noindex/nofollow, sitemap membership, mixed content, viewport, language, charset and JSON-LD validity. Optional canonical is an explicit URL, null for confirmed absence, or omitted for unknown.

Reject nonfixture/invalid URLs, classify HTTP responses, run content checks only on successful responses, distinguish unknown evidence from explicit findings, and aggregate by illustrative severity. Canonical differences, sitemap absence and redirects are review signals, not definitive errors. Output is a per-page findings/unknown list and severity counts. The example does not implement every observed source check (e.g. hreflang, cache headers, retry handling or HTML parsing).

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n; keep it inactive. This is a manually authored illustration, not the source export. It contains manual and Code nodes only, with no HTTP requests, schedules, credentials or live integrations. Use synthetic fixtures only.

Run `node test-fixtures.mjs` to evaluate the actual exported Code-node text with a mocked input helper. [Validation](validation.json): eleven passing local checks of status handling, technical classifications, missing evidence, canonical review and invalid fixtures. Native n8n import/runtime and actual website audits remain unverified.
