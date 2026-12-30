# Inactive SEO crawl coverage and link evidence candidate

Independent normalized-evidence adapter supporting existing Projects 30–32: **SEO - Website Health Audit**, **SEO - Technical SEO Audit** and **SEO - On-Page SEO Audit**. It addresses selected gaps in their source reviews without reproducing or changing the original cloud workflows.

## Purpose and scope

The [separate raw XML/HTML Python reference](../crawl-reference/README.md) tests parsing. This candidate instead reconciles bounded plans with already-normalized synthetic sitemap, robots decisions and page observations. It distinguishes discovery, attempted evidence, response identity, parsed content, indexing eligibility and incoming-link coverage.

## Trigger, inputs, steps and outputs

Manual fixture trigger → synthetic crawl evidence → reconcile crawl and link coverage.

| Input | Contract |
| --- | --- |
| Config | Fixed reserved HTTPS fixture origin, explicit cadence, strict boolean test mode, positive bounded limit and 1–30 second timeout. Daily/weekly/monthly caps are 20/100/500; test mode cap five. |
| Sitemap | Supplied status, XML format, parsed flag, explicit completeness and absolute normalized URLs. Reject out-of-origin, unsafe and duplicate entries. |
| Robots | Supplied parsed Googlebot decisions per exact URL, typed boolean; no request plan for unknown or blocked paths. |
| Responses | Supplied HTTP, timeout or network outcomes with exact request identity and URL. Duplicate or mismatched identities cannot yield successful content findings. |
| Parsed HTML | Explicit status, content type, noindex, canonical and normalized internal links with enumeration completeness. |

The workflow deduplicates and selects URLs deterministically, keeping the homepage first. It emits a request **plan only**, never a network call or empty-URL sentinel. It reconciles unordered observations by identity and reports discovered, selected, deferred, planned, observed response identities, parsed HTML and eligible candidate counts separately. HTTP errors, 304, redirects, missing and failed responses do not become parsed-content findings. A 200 parsed page with known allowed crawl, no noindex and self-canonical is merely an eligible candidate; alternate/missing canonical and blocked crawl require review.

Incoming internal-link evidence retains all source pages, deduplicates within each source, distinguishes self-links, and labels targets as observed missing, redirect review, observed HTML, HTTP failure review or unverified. Complete-selected-fixture coverage requires an explicitly complete sitemap, no deferred or newly observed unselected targets, all selected pages parsed with complete link evidence, and no response conflicts or unexpected identities. Even in that case no-incoming means only no incoming observed within the supplied fixture, not a proven orphan on the website.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. Manual and Code nodes only, no credentials, network requests, webhook, production data, schedule, storage or notifications. The fixed fictional fixture is embedded.

```sh
node test-fixtures.mjs
```

The harness executes the exact exported seed and terminal Code-node text with mocked n8n input. [Sanitized evidence](../../../docs/evidence/2026-12-30/seo-crawl-coverage-candidate.json) records 44/44 passing local cases and the workflow fingerprint. Native rehearsal is recorded below; connected acceptance remains pending.

## Limits

The manifest, robots decisions, parsed sitemap/HTML, header-normalized content type, link list and noindex/canonical flags are supplied, not independently verified. The strict URL subset deliberately excludes query strings, fragments, dot segments and non-simple paths; production URL normalization, redirect resolution, XML/robots parsing (including rule precedence), DNS/redirect allowlists, response collection, retry policy, HTTP headers, rendered content and TLS verification need separate integration work. No actual website crawl, Google indexing, orphan status, traffic improvement or ranking is asserted. The candidate is not an original sanitized cloud export or authorization to run production.

## Native n8n rehearsal — 30 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-crawl-coverage-native-n8n.json) · [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52698135623). Disposable n8n 2.50.6 passed **11/11 checks**, comprising the inactive original round-trip import and ten terminal executions with 46 assertions. Nine temporary variants change only the supplied synthetic seed, keeping the exact terminal Code node and graph. Fingerprint matches the earlier 44 local tests. No live crawl, production edit or connected acceptance. Dependency warnings were observed; not a security audit.

Reproduce from the repository root with `python3 scripts/check_crawl_coverage_runtime.py` in disposable n8n 2.50.6; `--preflight` prepares fixture variants without native execution.
