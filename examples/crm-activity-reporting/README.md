# Offline CRM Activity Reporting

An illustrative periodic CRM activity aggregation and replay-key example, distinct from the existing [lead management](../../workflows/20-espocrm-lead-management/README.md) and [outreach/reporting](../../workflows/02-lead-management-and-reporting/README.md) projects.

## Source review

A separate unpublished CRM performance-reporting design was observed in the source editor on 29 December 2026. It contains manual and scheduled branches, active-user filtering, weekly/monthly period stages, lead/call/meeting/task/opportunity aggregation, conversion calculations and record create/update and rank-update stages. Its execution history displayed no saved executions. No private records or metrics were opened. Original source JSON was not obtained. The editor topology does not prove source functionality, scheduling or correct CRM writes.

## Trigger, inputs, steps and outputs

A manual trigger with no schedule. Optional normalized synthetic Code-node input:
- `period`: type weekly (seven calendar days) or monthly (a complete calendar month), start, end. Dates are fixture labels, not a verified source scheduling timezone.
- `agents`: unique fictional IDs beginning with `fixture-`, active boolean and metric groups for leads, calls, meetings, tasks and opportunities. Each group is status `ok` with nonnegative integer total and completed counts for the **same defined cohort**, `empty`, or `error`; omitted data remains unknown.

Validate period and fictional identities, omit inactive fixtures, distinguish unavailable from zero, calculate per-group completion rates only with positive denominators, and prepare stable keyed review rows. Compute team rates from the sum of completed counts divided by the sum of totals only when all active fixtures have comparable available data. Partial reported totals are explicitly labelled; no complete team rate is inferred. This does not infer lead-to-sale conversion across different populations.

Output: period, coverage-aware team activity summary and fictional row previews with stable period keys. No live CRM queries, writes, real employee/customer records, ranking, scoring, employment decisions or messaging. The source ranking branch is deliberately not reproduced.

## Setup and evidence

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. The independent illustration contains only manual and Code nodes; it is not a direct source export. Use synthetic counts exclusively. Run `node test-fixtures.mjs` to execute the exported Code-node text with mocked input. [Validation](validation.json) records 12 passing local checks including calendar boundaries, cohort-weighted rates, missing data, stable replay identity and sensitive-field exclusion. Source equivalence, connected EspoCRM operations and production runs remain unverified.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/crm-review-native-n8n.json) verified the inactive round-trip import and two terminal executions in temporary seeded copies preserving the original Code-node parameters: partial cohort suppression and a complete monthly empty-count case. The source fingerprint was verified against main. Synthetic evidence only; no production or connected provider validation.

## CRM cohort reconciliation candidate — 30 December 2026

[Inactive candidate](cohort-reconciliation-candidate/README.md) · [42/42 local checks](../../docs/evidence/2026-12-30/crm-activity-cohort-candidate.json). Closed Dubai period, per-cell coverage reconciliation and synthetic event deduplication; partial and mismatched counts cannot produce complete-cohort rates. Team-level only, no ranking or writes; native rehearsal recorded below.

[Native CRM cohort rehearsal](../../docs/evidence/2026-12-30/crm-activity-cohort-native-n8n.json): 14/14 isolated checks, 136 terminal assertions; no connected acceptance.
