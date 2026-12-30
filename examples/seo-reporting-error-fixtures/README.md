# Offline SEO Reporting and Error Handling

A combined illustrative output boundary for reporting and error normalization, complementing [scoring and issue lifecycle](../seo-scoring-lifecycle/README.md) and [advisory/storage](../advisory-storage-contract/README.md).

## Source review

The remaining two unpublished SEO component designs were reviewed on 29 December 2026. One showed report-formatting and alert/digest/portfolio modes, changed critical-issue gating and outbound channel controls. The other showed a callable/error-triggered normalization branch, database logging and an important-failure notification gate. Both source execution histories displayed no saved executions. Original JSON was not obtained. Messaging integrations were excluded from this example and were not exercised.

## Trigger, inputs, steps and outputs

Manual trigger with optional normalized synthetic input:
- `mode` (alert, digest, portfolio), boolean `testMode` (default true), boolean `emailEnabled` (default false).
- `sites`: unique fixture site IDs, outcomes (successful, warning, critical, failed), optional 0–100 scores, issues with unique fixture IDs, P0–P4 severity and lifecycle state, optional explicit downtime/major-anomaly flags.
- `errors`: fixture site/event IDs, whitelisted stage/kind, optional HTTP status, explicit important flag. Raw messages, tokens, stacks and arbitrary payload fields are not copied.

Validate rows, aggregate site/outcome/new/resolved counts and average **reported** score with coverage count. Alert candidates consist of new/worsened P0, explicitly important P1, downtime, major-anomaly review and important normalized error groups. Existing/minor issues are suppressed; not rechecked does not count as resolved. Group errors by synthetic site/stage/kind/status, deduplicate matching event replays and reject conflicting event identities. The grouped occurrence count covers the supplied fixture batch only, not persistent history.

Output: report preview, counts, candidates and sanitized error groups, plus draft-eligibility status. Test mode suppresses email eligibility and prefixes the title. No content means no alert draft. All output is review-only and `sendEnabled` is always false, regardless of configuration. No message, database write, external request, schedule or automatic action is implemented.

## Setup and evidence

Import [workflow.json](workflow.json) into a disposable n8n instance and keep inactive. This is an independently authored example, not either source export; it uses manual and Code nodes only. Inputs must be normalized fixtures; it is not confirmed to consume the other examples directly or implement the full source portfolio report, error trigger, database persistence or delivery retries.

Run `node test-fixtures.mjs` to execute the actual Code-node text with mocked input. [Validation](validation.json) records 15 passing local checks, including alert suppression, test-mode gate, safe error normalization, duplicate replay, score coverage and rejection of invalid fixtures. Source equivalence, persistent logging and actual delivery remain unverified. No production configuration changed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: repeated error deduplicated and test mode suppresses sending. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Cloud error handler source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-error-handler-source-controls.json) · [Synthetic predicate regression](error-source-predicate-regression.mjs). The unpublished cloud source shows no saved executions. Its error key groups by site/workflow/node/type, not URL or HTTP status; repeated conflict increments occurrence count and does not update run/URL. Twelve synthetic checks reproduce severity precedence, key collisions, malformed inputs and non-idempotent event replay. The existing independent fixture instead groups normalized errors by stage/kind/status and validates unique event IDs. Run `node error-source-predicate-regression.mjs`. Actual retries, database connection/commit, redaction, full source and connected behavior remain unverified. No database write or notification.

## Cloud reporting source controls — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-reporting-source-controls.json) · [Synthetic predicate regression](reporting-source-predicate-regression.mjs). Selected cloud formatter and email gates show status-based P0/P1 issue filtering, major anomalies without status gate and digest counters supplied by upstream inputs. Test-mode email suppression applies only to portfolio mode, unlike this independent example. Run `node reporting-source-predicate-regression.mjs` for fourteen synthetic checks including expected gap cases. Neither native execution nor actual delivery verified; no production changes.

## Coverage-aware reporting and error candidate — 30 December 2026

[Inactive candidate](coverage-reporting-candidate/README.md) · [52/52 local checks](../../docs/evidence/2026-12-30/seo-coverage-reporting-candidate.json). Derived scope counts, severity separate from coverage, P0 review, all-mode test suppression, normalized event identity and group metadata. No actual notification, retry or persistence; native rehearsal recorded below.

[Native coverage reporting rehearsal](../../docs/evidence/2026-12-30/seo-coverage-reporting-native-n8n.json): 15/15 isolated checks, 143 terminal assertions; no connected acceptance.
