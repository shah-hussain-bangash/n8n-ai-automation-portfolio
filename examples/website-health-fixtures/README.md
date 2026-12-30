# Offline Website Health and Crawl Planning

A fixture-based demonstration of health classification and bounded sitemap-derived crawl planning, complementing rather than duplicating the [uptime monitor](../../workflows/16-uptime-monitor/README.md).

## Source review

The source editor showed a separate unpublished callable health workflow with configuration validation, homepage/robots/sitemap fetches, sitemap-index and child-sitemap processing, and a health-result branch. Source notes described GET-only retrieval, deduplication, prioritization and run-dependent caps. Execution history displayed no saved executions. These are observed design details, not verified deployed behavior. Original JSON was not obtained.

## Trigger, inputs, steps, output

Manual trigger with synthetic defaults; optional Code-node input contains an HTTPS `.invalid` origin, `runType`, boolean `testMode`, normalized `responses` (homepage, robots and sitemap HTTP statuses), and pre-parsed `sitemapEntries` (URL and optional priority).

Classify known responses, distinguish absent results, reject invalid or cross-origin entries, remove fragments, collapse duplicate URLs using maximum priority, sort and cap the crawl list. Output checks, rejected/duplicate counts, deferred count and bounded URL list. Illustrative local limits are daily 50, weekly 200, monthly 500, and test mode two; these are **example choices**, not verified source settings.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n, keeping it inactive. The example is authored from selected observed concepts, not a source export. It contains manual and Code nodes only; no credentials, schedules, HTTP fetches, sitemap XML parser, notifications or live integrations. Use synthetic inputs only.

Run `node test-fixtures.mjs` from this directory to execute the actual exported Code-node text using a mocked input helper. [Validation](validation.json): nine passing local checks, including cap boundaries, deduplication, priority, invalid URLs, and missing versus failed status. Robots directives, sitemap parsing, live response collection and production execution remain unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: failed robots check, absent sitemap response, duplicate URL and capped list. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

### Supplemental raw crawl reference

[Independent offline Python reference](../technical-seo-fixtures/crawl-reference/README.md) parses supplied sitemap XML and HTML and flags response, canonical and robots issues. [35/35 local and hosted cases](../../docs/evidence/2026-12-29/technical-crawl-reference.json) passed. It does not modify this inactive workflow or establish live crawl or Google indexing evidence.

## Cloud website health source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-website-health-source-controls.json) · [Synthetic regression](source-predicate-regression.mjs). Run `node source-predicate-regression.mjs` for sixteen isolated cases. The observed source's homepage-only status, robots global-block regex, sitemap sentinel, negative limits and cross-origin/non-HTTP normalization need connected acceptance. The independent fixture is not equivalent to the source. No actual requests, indexing or production modifications.

[Shared inactive crawl coverage candidate](../technical-seo-fixtures/crawl-coverage-candidate/README.md): [44/44 synthetic checks](../../docs/evidence/2026-12-30/seo-crawl-coverage-candidate.json) cover strict scope and caps, sitemap and robots evidence, no empty sentinel, and separate response coverage. No live crawl.

[Native crawl coverage evidence](../../docs/evidence/2026-12-30/seo-crawl-coverage-native-n8n.json): 11/11 isolated checks, including unavailable/blocked robots, sitemap failure and empty bounded plan; no real website access.
