# CRM activity cohort reconciliation candidate

Independent inactive reference for **Project 39: Offline CRM Activity Reporting**. Extends the prior aggregate-count fixture with event-level reconciliation, without asserting equivalence to the observed separate periodic CRM source design. The source review is in the [parent project](../README.md); the exact source export is unavailable.

## Purpose, trigger and inputs

Manual trigger with entirely fictional activity data. Required inputs: fixture report ID; complete weekly/monthly Dubai calendar period; UTC observation cutoff; explicit expected roster IDs; per-agent/per-kind coverage declarations and evidence IDs; raw synthetic activity identity, kind, occurrence and optional completion timestamp. Activity kinds are leads, calls, meetings, tasks and opportunities. No employee or customer data is used.

## Steps and outputs

1. Require a closed Monday–Sunday week or full calendar month, using UTC+04:00 for the Dubai fixture window. The right boundary is exclusive.
2. Validate a unique roster and coverage cells (complete, partial, unavailable). Missing cells remain unknown; complete requires declared numeric counts; counts reconcile against unique observed events. Mismatch cells are excluded rather than reported as zero.
3. Reject out-of-scope activities, malformed timestamps and conflicting activity replays; deduplicate identical events in the supplied batch. Completion must not precede occurrence or follow the observation cutoff. Completions after the period boundary are not counted for the period.
4. For each metric, derive reported counts and coverage directly; only calculate a complete-cohort completion rate when every expected cell is complete and the denominator is positive. Legitimate zero totals are preserved without inventing a rate. These are activity counts, not lead conversion, sales revenue or personnel performance.
5. Output team-only aggregate data, coverage denominator, unique/replay counts and a stable synthetic period/roster key; no individual performance rows or rankings. The workflow has no send, write, provider call or employment-decision authority.

## Setup and integrations

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. Manual and Code nodes only. Run `node test-fixtures.mjs` for exact Code-node tests with mocked input. There are no live EspoCRM/other CRM integrations, schedules, credentials or persistence.

## Verified evidence

[42/42 local fixture checks](../../../docs/evidence/2026-12-30/crm-activity-cohort-candidate.json) passed on 30 December 2026 (Dubai). Includes half-open timezone windows, leap-year month, incomplete cells, count mismatches, weighted rate, identity conflicts, replay and unknown field rejection. Native candidate rehearsal is recorded below.

## Limitations

The fixed offset, weekly boundary and activity-completion definition are independent fixture policy choices. Source coverage/evidence IDs and roster are supplied declarations, not verified CRM results; no paging, as-of source snapshot, historical membership, integration or cross-period comparison. The synthetic report key contains the fictional roster to preserve scope identity, not an actual personnel identifier or a durable idempotency store. No real data, employment decisions, CRM writes, notifications, production changes or actual business outcomes. Connected acceptance requires authorized privacy-safe aggregate reporting, source contract, independent paging reconciliation and approved isolated testing.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/crm-activity-cohort-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52708895131). 14/14 native checks (inactive import plus thirteen executions), 136 terminal assertions in disposable n8n 2.50.6; 42 local tests repeated in CI. No CRM access, individual rankings or writes. Connected acceptance remains pending; runtime dependency warnings noted.
