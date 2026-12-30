# Offline Technical SEO Findings

A fixture-based technical audit classification example, separate from traffic collection and basic uptime checks.

## Source review

The source editor showed a separate unpublished callable workflow that expands a crawl list, fetches pages, evaluates technical checks and aggregates findings. Notes described GET-only retrieval without following redirects, deterministic status, indexability, URL, metadata and structured-data checks, and informational header checks. Execution history displayed no saved executions. Original source JSON was not obtained; the visible design is not evidence of working live fetch, parsing, retry or severity logic.

## Trigger, inputs, steps, output

Manual trigger with synthetic defaults. Optional Code-node input contains `pages`, a list of normalized response fixtures with `.invalid` URLs and observed HTTP status; optional booleans cover robots permission, noindex/nofollow, sitemap membership, mixed content, viewport, language, charset and JSON-LD validity. Optional canonical is an explicit URL, null for confirmed absence, or omitted for unknown.

Reject nonfixture/invalid URLs, classify HTTP responses, run content checks only on successful responses, distinguish unknown evidence from explicit findings, and aggregate by illustrative severity. Canonical differences, sitemap absence and redirects are review signals, not definitive errors. Output is a per-page findings/unknown list and severity counts. The example does not implement every observed source check (e.g. hreflang, cache headers, retry handling or HTML parsing).

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n; keep it inactive. This is a manually authored illustration, not the source export. It contains manual and Code nodes only, with no HTTP requests, schedules, credentials or live integrations. Use synthetic fixtures only.

Run `node test-fixtures.mjs` to evaluate the actual exported Code-node text with a mocked input helper. [Validation](validation.json): eleven passing local checks of status handling, technical classifications, missing evidence, canonical review and invalid fixtures. Actual website audits remain unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: 503 and 404 findings distinguished in three synthetic rows. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Raw sitemap and HTML reference

See the [offline crawl reference](crawl-reference/) for bounded synthetic raw sitemap XML, HTML canonical and indexability checks. This is supplemental sample code, not live indexing evidence or a production workflow change.

## Cloud technical SEO source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-technical-source-controls.json) · [Synthetic predicate regression](source-predicate-regression.mjs). Run `node source-predicate-regression.mjs` for fourteen isolated cases. The original source's expansion does not validate/deduplicate URLs, emits a blank placeholder on empty input and accepts negative timeout. Selected checks have robots rule-precedence and failed-fetch false-positive gaps; aggregation counts all non-skipped items. Existing independent examples distinguish failed content evidence and use synthetic-only inputs. No native execution, real HTTP request, connected acceptance or production change.

## Inactive crawl coverage and link evidence candidate — 30 December 2026

[Candidate and setup](crawl-coverage-candidate/README.md) · [44/44 verified local checks](../../docs/evidence/2026-12-30/seo-crawl-coverage-candidate.json). The normalized-evidence adapter validates bounded plans, guards against missing/failed/duplicate responses, separates crawl/eligibility and preserves incoming link sources. Native rehearsal is recorded below; connected acceptance remains pending. The earlier raw parser reference is separate.

[Native crawl coverage candidate](../../docs/evidence/2026-12-30/seo-crawl-coverage-native-n8n.json): 11/11 isolated checks (one inactive original import + ten native executions), 46 terminal assertions. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52698135623). No actual web requests or indexing verification.
