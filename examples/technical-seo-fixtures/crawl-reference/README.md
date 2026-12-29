# Technical SEO crawl reference

Offline companion to project 31 (technical SEO), with reusable checks for projects 30 (website health) and 35 (SEO scoring lifecycle). This is an independent Python reference, not a replacement for or an export of the production n8n workflows.

## Run

```sh
python3 examples/technical-seo-fixtures/crawl-reference/test_technical_audit.py
```

Python standard library only. The fixtures supply raw sitemap XML, HTML and response metadata for reserved synthetic .invalid URLs. No HTTP, website credentials, GA4 credentials or production data are used.

```mermaid
flowchart LR
 A[Supplied sitemap XML] --> B[Bounded same-origin discovery]
 B --> C[Supplied response and HTML fixtures]
 C --> D[Status, canonical and robots checks]
 D --> E[Prioritized findings and coverage]
```

The implementation checks nested sitemap indexes, duplicates, cycles, missing documents and malformed XML; rejects DTD/entities and out-of-scope URLs; checks response status, bounded redirect chains, head canonicals, robots metadata and supplied crawl permission. Limits: 20 sitemap documents, 500 discovered URLs, 250,000-character bodies and ten redirect hops. Findings use illustrative P0–P2 priorities, not guaranteed ranking impact.

A self-canonical 200 HTML page with known allowed crawl status and no noindex directive is merely an eligible candidate. Coverage concerns only the bounded fixtures. There is no live crawl, robots.txt parser, rendering, search engine inspection, Google indexing or ranking verification. Header directive handling is simplified; canonical target checks use supplied status only. No n8n configuration is changed.

## Verified evidence

[Permanent test report](../../../docs/evidence/2026-12-29/technical-crawl-reference.json) · [Hosted CI](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52522485662). All 35 cases passed locally and in GitHub Actions; identical case results and implementation fingerprint were checked. The two environments repeat the same suite, not 70 separate cases.
