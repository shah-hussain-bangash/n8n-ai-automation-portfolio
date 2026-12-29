# Offline Monitoring Completion Gate Rehearsal

## Purpose

Follow-up to the [29 December saved execution audit](../../docs/evidence/2026-12-29/website-monitoring-trigger-review.json): three scheduled runs succeeded without downstream monitoring because the saved schedule trigger had no outgoing connection. This independently authored inactive proof of concept demonstrates preflight topology validation and a completion gate. It is not the original source export, a production repair or a new portfolio project.

## Architecture

```mermaid
flowchart LR
  A[Manual fixture trigger] --> B[Seed synthetic check results]
  B --> C[Validate expected site coverage]
  C --> D{Complete and consistent?}
  D -->|Yes| E[Complete rehearsal report]
  D -->|No| F[Fail closed]
```

The trigger and three Code nodes are connected in one serial path. There is no schedule, HTTP, browser, analytics, ranking, spreadsheet or notification integration. No website visits or provider calls occur. The supplied seed explicitly labels fictional expected site IDs and fictional up/down observations; it is not evidence of website availability.

## Inputs and outputs

The coverage Code node accepts `fixtureOnly: true`, one to 100 unique synthetic expected site IDs, and at most 100 synthetic result records containing site ID, status (up/down/error) and HTTP status. It rejects invalid or unexpected records, missing or duplicated IDs, transport errors and inconsistent status codes. A valid down result counts as an observed check without counting as healthy. The final node throws on incomplete coverage. The seeded successful case contains two fictional observations: one up, one down. It reports zero external requests and no production validation.

## Reproduce

The workflow is inactive and credential-free. For the verified offline checks, run:

```sh
node test-fixtures.mjs
```

The test runner executes the exact Code-node JavaScript from [workflow.json](workflow.json) and validates the expected four-node serial topology. It fails if a required connection or the gate is missing or disabled. [Validation JSON](validation.json) includes the 18 passing checks and the workflow SHA-256 fingerprint. A subsequent [native n8n rehearsal](../../docs/evidence/2026-12-29/reliability-native-n8n.json) verified the inactive round-trip import and complete seeded terminal report in disposable n8n 2.50.6. Keep the example inactive; no connected monitoring or production repair has been performed.

## Production repair acceptance checklist

- Obtain the authorized original published and editor source exports; compare versions and preserve the rollback copy.
- Resolve both observed schedules and duplicate paths deliberately. Do not simply publish the current draft.
- Ensure the intended trigger reaches the ingest, monitoring, coverage and terminal reporting paths; exclude Slack from the audit.
- Run a reviewable graph preflight plus a synthetic isolated run before any production change. A runtime gate cannot fire if its own upstream graph is disconnected; require an independent check of the terminal node's execution and coverage.
- Use authorized read-only endpoints and explicitly exclude synthetic visits from business analytics if a connected test is approved.
- Seek separate approval before applying a production repair. After approval, observe the next scheduled run and verify terminal check records and coverage, independently of overall n8n success status.

No production workflow, schedule, credentials, reports, or live integrations changed. The provenance of the disconnected revision remains unknown.

## Independent watchdog reference

[Reference implementation and tests](watchdog-reference/README.md) model an independent expected-slot check, durable monitoring-gap and site-incident transitions, repeated event suppression and verified recovery. This is a separate synthetic Python/SQLite reference, not a production repair or an actual monitoring integration.

[Verified 27/27 local and hosted reference cases](../../docs/evidence/2026-12-29/monitoring-watchdog-reference.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52519037219). The synthetic watchdog detects missing/trigger-only/partial execution, keeps site incidents open through uncertain observations, confirms recovery only on consecutive complete checks, and records local events once. Original inactive n8n gate and production schedules unchanged.
