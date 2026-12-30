# Offline Organization Criteria Matching

A review-only candidate filtering example for fictional organizations, upstream from existing [lead ingestion](../../workflows/07-real-estate-lead-agent/README.md) and [outreach reporting](../../workflows/02-lead-management-and-reporting/README.md) projects.

## Source review

A separate unpublished lead-finder design was observed in the source editor on 29 December 2026. Visible stages included manual criteria collection and normalization, a scheduled branch with saved criteria, website matching, contact extraction and saving new prospects. The execution history displayed no saved executions. Collapsed provider groups, original source JSON and connected behavior were not verified. No personal contact information was opened or obtained.

This independent example illustrates **only organization-level filtering of supplied fictional rows**. It does not implement the source's discovery, contact extraction, storage or scheduling branches.

## Trigger, inputs, steps and outputs

Manual trigger, no schedule. Optional Code-node input:
- `criteria`: synthetic category and region tags (both begin with `fixture-`), plus a 1–50 selection limit.
- `organizations`: fictional `.invalid` domain, category, region, boolean approvedForReview and sourceStatus (available/unavailable).
- `existingDomains`: known fictional domains for duplicate prevention.

Normalize criteria and domains, reject malformed/nonfixture values, consolidate exact duplicates, hold conflicting rows, exclude known/unavailable/unapproved/nonmatching organizations, sort by domain and cap the preview. The review-approval flag is a **synthetic fixture field**, not real consent or permission to contact people. Output: organization-level candidate previews and filtering counts only. Contact fields are not copied. Contact extraction, outreach and writes are always disabled.

The example does not browse, search, scrape, enrich people, extract addresses, or connect to external providers. No real personal or business record is included.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. It contains manual and Code nodes only and is independently authored, not a direct source export. Use synthetic inputs only. Run `node test-fixtures.mjs` to execute the exported Code-node text with mocked input. [Validation](validation.json) records 12 passing local checks including normalized criteria, duplicate/conflict handling, review eligibility, bounds and private-field exclusion. Provider configuration, source equivalence and actual prospect search/storage remain unverified.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/crm-review-native-n8n.json) verified the inactive round-trip import and two terminal executions in temporary seeded copies preserving the original Code-node parameters: approved fictional organization selection, conflict exclusion and no extraction/no outreach/no writes. The source fingerprint was verified against main. Synthetic evidence only; no production or connected provider validation.

## Extended qualification candidate

[Review-only B2B qualification candidate](qualification-candidate/README.md) — [50/50 local fixture checks](../../docs/evidence/2026-12-30/b2b-organization-qualification-candidate.json). Bounded organization fit ranking, suppression and evidence holds with no real prospect data or side effects. [Native evidence](../../docs/evidence/2026-12-30/b2b-organization-qualification-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52710705926). 15/15 native checks (one inactive import and fourteen seeded executions, including two expected rejections), 128 recorded assertions, and 50/50 local tests repeated in CI. Disposable n8n 2.50.6; no real organization or individual information, provider calls, outreach, writes or production acceptance. Dependency and action deprecation warnings require separate review.
