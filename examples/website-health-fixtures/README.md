# Offline Website Health and Crawl Planning

A fixture-based demonstration of health classification and bounded sitemap-derived crawl planning, complementing rather than duplicating the [uptime monitor](../../workflows/16-uptime-monitor/README.md).

## Source review

The source editor showed a separate unpublished callable health workflow with configuration validation, homepage/robots/sitemap fetches, sitemap-index and child-sitemap processing, and a health-result branch. Source notes described GET-only retrieval, deduplication, prioritization and run-dependent caps. Execution history displayed no saved executions. These are observed design details, not verified deployed behavior. Original JSON was not obtained.

## Trigger, inputs, steps, output

Manual trigger with synthetic defaults; optional Code-node input contains an HTTPS `.invalid` origin, `runType`, boolean `testMode`, normalized `responses` (homepage, robots and sitemap HTTP statuses), and pre-parsed `sitemapEntries` (URL and optional priority).

Classify known responses, distinguish absent results, reject invalid or cross-origin entries, remove fragments, collapse duplicate URLs using maximum priority, sort and cap the crawl list. Output checks, rejected/duplicate counts, deferred count and bounded URL list. Illustrative local limits are daily 50, weekly 200, monthly 500, and test mode two; these are **example choices**, not verified source settings.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n, keeping it inactive. The example is authored from selected observed concepts, not a source export. It contains manual and Code nodes only; no credentials, schedules, HTTP fetches, sitemap XML parser, notifications or live integrations. Use synthetic inputs only.

Run `node test-fixtures.mjs` from this directory to execute the actual exported Code-node text using a mocked input helper. [Validation](validation.json): nine passing local checks, including cap boundaries, deduplication, priority, invalid URLs, and missing versus failed status. Native import/runtime, robots directives, sitemap parsing, live response collection, and production execution remain unverified.
