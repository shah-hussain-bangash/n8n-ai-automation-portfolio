# Offline On-Page SEO Findings

An illustrative audit classifier for already-extracted page elements and link-status fixtures. It complements the [technical findings example](../technical-seo-fixtures/README.md), which focuses on HTTP, indexability and canonical signals.

## Source review

The separate unpublished callable source design showed crawl-list expansion, page retrieval, extraction, on-page analysis, link collection and status checking, and result aggregation. Its notes describe a read-only check of metadata, headings, word count, images, links and social metadata, and a bounded internal/external link sample. Its execution history displayed no saved executions. Original JSON was not obtained; the design is not proof of live retrieval or parsing.

## Trigger, input, steps and output

A manual trigger starts built-in synthetic fixtures. Optional Code-node input: `pages`, containing HTTPS `.invalid` URLs, extracted title/description, H1 count, word count, normalized image alt/decorative fields and link kind/status. Null or empty metadata can be reviewed separately from omitted fields. The classifier normalizes duplicate titles/descriptions, identifies H1/content/alt review signals, and samples up to 60 internal and 30 external link fixtures **per page**. It distinguishes failed, redirected, unavailable and deferred links. Output: per-page findings and unknown fields, link tallies and rejected count.

The 20–65 title, 70–160 description and 250-word review thresholds, per-page sampling and duplicate normalization are illustrative choices, not verified source settings or universal SEO requirements. Multiple H1s, short copy or empty nondecorative alt text warrant context review. The example does not parse HTML or determine orphan pages, anchors, social metadata or canonical consistency.

## Setup and evidence

Import [workflow.json](workflow.json) into a disposable n8n instance and keep it inactive. It includes only manual and Code nodes; no credentials, schedule, network calls or live integrations. The file is independently authored from selected design concepts, not the source export. Use synthetic inputs only.

Run `node test-fixtures.mjs` to execute the exported Code-node text with a mocked input helper. [Validation](validation.json) records nine passing local checks including duplicate detection, metadata absence, heading/alt handling and bounded link counts. Actual website checking remains unverified.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: duplicate titles, empty description, missing H1 and broken link. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Cloud on-page SEO source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-on-page-source-controls.json) · [Synthetic predicate regression](source-predicate-regression.mjs). Run `node source-predicate-regression.mjs` for fourteen selected cases. The source uses 30–65 title, 70–160 meta and 300-word review thresholds; global link caps 60/30 and exact-text duplicate comparison differ from the illustrative per-page fixture. Failed page metadata, outgoing-link orphan indicator, empty-link fallback, first-source deduplication and positional response pairing are review gates. No native execution or network request; original export and connected acceptance remain pending.

[Shared inactive crawl coverage candidate](../technical-seo-fixtures/crawl-coverage-candidate/README.md): [44/44 synthetic checks](../../docs/evidence/2026-12-30/seo-crawl-coverage-candidate.json) retain all observed link sources, correlate exact response identity and distinguish incomplete scope from no incoming evidence. No verified orphan or indexing claim.

[Native crawl coverage evidence](../../docs/evidence/2026-12-30/seo-crawl-coverage-native-n8n.json): 11/11 isolated checks, including incoming source retention and incomplete versus complete selected fixtures; no verified website orphan status.
