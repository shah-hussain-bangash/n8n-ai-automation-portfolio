# Project 40 — Evidence-aware B2B organization qualification

An independent, inactive organization-level matching candidate building on the [offline criteria matching example](../README.md). It does not replicate an original production workflow or perform discovery, scraping, contact extraction, enrichment, outreach or database writes.

## Workflow and setup

Import [workflow.json](workflow.json) into a disposable n8n instance. Keep inactive. It contains only a manual trigger and an exact JavaScript Code node. Seed exactly one input item with [sample-input.json](sample-input.json) for rehearsal; the unseeded manual trigger intentionally fails closed. Run `node test-fixtures.mjs` to reproduce local checks against the exported Code-node text.

```mermaid
flowchart LR
 A[Fictional organization batch] --> B[Validate criteria and ledgers]
 B --> C[Canonicalize and reconcile domains]
 C --> D[Suppress known or conflicting records]
 D --> E[Review evidence and business fit]
 E --> F[Rank and bound review candidates]
 F --> G[Human review only]
```

## Input contract

- Scope exactly `synthetic_offline_only`; one fixture batch ID.
- Criteria: one to twenty distinct normalized `fixture-` category and region tags per list; limit 1–50.
- Organization records: fictional .invalid domain, fixture category and region, review approval boolean, declared source availability, need, timing, budget and fixture evidence ID.
- Required existing and suppressed domain arrays; batch and each ledger capped at 10,000 entries. No contact fields are required or propagated.
- Domains are lowercased, trailing dot and leading www normalized; no URL parsing or provider calls. Domain is a fixture identity proxy, not a validated real-world legal entity key.

## Qualification and precedence

The supplied suppression ledger overrides everything. Identifiable malformed or contradictory rows are held as conflicts, otherwise existing records, unavailable sources, unapproved rows, and criteria mismatches are excluded. A definite absent need or misaligned budget is low fit; unknown need, timing or budget is held for additional evidence rather than treated as zero.

| Evidence flag | Fixture points |
| --- | ---: |
| Confirmed need / possible need | 50 / 25 |
| Near-term / later timing | 30 / 10 |
| Aligned budget | 20 |

At least 70 points are required; 90+ is high priority. Deterministic descending score then ascending domain order, bounded by limit. All candidates are marked review required; all extraction, outreach and writes are disabled. A score is a transparent example rule, **not AI inference, a real lead probability, or automatic permission to contact anyone**. Evidence IDs and approval flags are supplied fictional declarations, not independently authenticated evidence or consent.

One unique identifiable domain receives exactly one disposition; row-level malformed and duplicate counts are separate. Qualified count equals selected plus deferred. Replaying a batch yields the same preview but does not persist cross-run deduplication; the caller must supply the relevant synthetic ledgers.

## Evidence and limitations

[50/50 local synthetic checks](../../../docs/evidence/2026-12-30/b2b-organization-qualification-candidate.json) executed using the exact exported Code-node text in Node.js. Tests cover canonicalization, criteria validation, score boundaries, suppression, malformed/contradictory rows, replay, privacy-safe allowlisting and reconciliation.

Connected CRM, real source completeness, entity resolution, evidence provenance, calibrated business scoring, and security/production acceptance are pending. No production settings, actual organization/person data, schedules or provider credentials were changed or used.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/b2b-organization-qualification-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52710705926). 15/15 native checks (one inactive import and fourteen seeded executions, including two expected rejections), 128 recorded assertions, and 50/50 local tests repeated in CI. Disposable n8n 2.50.6; no real organization or individual information, provider calls, outreach, writes or production acceptance. Dependency and action deprecation warnings require separate review. The original was round-trip imported inactive; seeded copies preserve the candidate Code-node parameters. The independently computed source and code fingerprints match the hosted output. The rule-based policy is illustrative, and production security and provider acceptance remain pending.
