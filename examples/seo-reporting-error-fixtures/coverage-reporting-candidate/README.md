# Coverage-aware SEO reporting and error handling candidate

Independent inactive reference for Project 38: **SEO - Reporting & Alerts** and **SEO - Error Handler & Logger**. Based on the gaps documented in [reporting](../../../docs/evidence/2026-12-30/seo-reporting-source-controls.json) and [error handling](../../../docs/evidence/2026-12-30/seo-error-handler-source-controls.json) source-control reviews, not the original cloud exports.

## Purpose, trigger and inputs

Manual fixture trigger. Input: fictional run ID, alert/digest/portfolio mode, strict test and email booleans, expected site IDs, bounded unique site outcomes, optional nullable scores, issue/anomaly evidence references and lifecycle, plus normalized synthetic error events with site/run, stage, kind, fixture URL, HTTP status, retry metadata and UTC time. No credentials or live raw error payloads.

## Workflow steps and outputs

1. Validate expected scope and unique observed sites. Reconcile complete, partial, failed, unavailable, missing outcomes; derive counts instead of trusting upstream summary totals.
2. Report coverage and operational severity separately. Report the observed score mean and its denominator; withhold the portfolio score for incomplete coverage, missing scores or unresolved P0. Complete coverage is not proof of successful site health.
3. Keep unresolved P0 in an independent review queue; alert on new/worsened/reopened P0 and explicitly important P1. Resolved or not-rechecked findings do not become new alerts. Anomaly lifecycle is checked as well.
4. Normalize structured error data only; discard raw fields. Deduplicate identical normalized event IDs in the batch and reject conflicting replay. Group distinct events by site/run/stage/kind/URL/status using structured keys, preserve first/last occurrence and max retry count. Illustrative severity policy gives downtime P0, auth/config/storage and server failures P1, transient rate limit/timeout P3 unless overridden by higher priority explicit kind.
5. Produce a review-only report and alert candidates. Test mode suppresses every reporting mode; disabled channel and no alert candidates have explicit statuses. No real send, database write, automatic retry or external call; retry count is metadata only.

## Setup and integrations

Import [workflow.json](workflow.json) into disposable n8n with activation off and manually execute the synthetic seed. Only manual and Code nodes are present. With Node.js installed, run `node test-fixtures.mjs` here. No external integrations are connected.

## Verified evidence

[52/52 local fixture checks](../../../docs/evidence/2026-12-30/seo-coverage-reporting-candidate.json) passed on 30 December 2026 (Dubai). Exact exported Code-node JavaScript executed under mocked input. Scope reconciliation, null/zero distinction, priority/lifecycle, test-mode suppression, event deduplication, distinct groups and normalized error validation are covered. Native candidate rehearsal is recorded below.

## Limitations and remaining acceptance gates

Expected scope and score/evidence/lifecycle declarations are fixture inputs, not verified upstream facts; no previous-period trend calculation. Severity policy is illustrative. Per-batch deduplication does not provide durable cross-run idempotency, persistent event logging, concurrency control or delivery acknowledgement. Raw error fields are excluded from outputs, not a validated ingestion or redaction service; input byte caps and real sensitive payload tests are not established. No actual Error Trigger linkage, SMTP delivery, PostgreSQL persistence, production execution, website or schedule change, or SEO traffic improvement. Verify these separately in authorized isolated environments before connected acceptance.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-coverage-reporting-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52707434983). 15/15 native checks (inactive import plus fourteen executions), 143 terminal assertions in disposable n8n 2.50.6; 52 local tests repeated in CI. No notifications or persistence. Connected acceptance remains pending; runtime dependency warnings noted.
