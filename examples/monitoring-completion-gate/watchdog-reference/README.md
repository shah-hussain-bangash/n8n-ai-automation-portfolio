# Independent monitoring watchdog reference

A local, synthetic-only Python/SQLite reference for the missing-terminal problem found in the published monitoring workflow. It is separate from the inactive n8n completion gate. It does not access n8n, websites, analytics, spreadsheets or notification providers.

```mermaid
flowchart TD
  A["Independent expected-slot check"] --> B{"Terminal and coverage verified?"}
  B -->|No| G["Monitoring gap - retain prior site state"]
  B -->|Yes| C{"Synthetic HTTP and content observations"}
  C -->|Two consecutive 5xx checks| D["Open site incident once"]
  C -->|Two consecutive verified 2xx checks| E["Confirm recovery if incident open"]
  C -->|Uncertain| G
  D --> F["Transactional local event ledger"]
  E --> F
  G --> F
```

## Reference policy

- An independent caller evaluates each expected slot after a grace deadline. The illustrative cadence is one hour with five minutes of grace; it does not represent or alter the production six-hour schedule. Slots must be processed in order. A missing slot is evaluated explicitly, not silently skipped.
- Overall n8n success is not sufficient. A terminal execution indicator, timely completion and exact inventory coverage must be present. Duplicate, missing and unexpected results fail coverage.
- A 5xx response counts as a failure observation; transport errors, 4xx and unverified content are uncertain. A verified 2xx requires successful transport and an explicit content check. These choices are illustrative and deliberately conservative; actual endpoint-specific policies must be approved.
- Two consecutive complete failing observations open a site incident; two consecutive complete healthy observations close an open incident. Incomplete slots reset streaks but do not erase the last confirmed state. A complete slot can resolve a monitoring gap without resolving a site incident.
- The local SQLite ledger records incident and monitoring-gap transitions atomically, suppresses repeated events, maintains state through restart, and rejects conflicting replays or inventory changes. Identical concurrent evaluation creates one event.
- No alerts are sent. Stored event rows are audit records only, not proof of notification delivery. The input timestamps and terminal/content observations are synthetic. Real implementation requires independent trusted scheduler/read-only execution inspection, endpoint probes, shared durable state, alert delivery/reconciliation and production-approved thresholds. There is no automatic repair.

## Reproduce

```sh
python3 test_monitoring_watchdog.py
```

Python standard library only; each test uses a disposable SQLite database. Tests cover reference state transitions, coverage failure, alert-event deduplication, replay, restart and actual concurrent local transactions. No websites are visited and no production schedule changes.

## Verified evidence — 29 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-29/monitoring-watchdog-reference.json) · [Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52519037219). All 27 cases passed locally and on the hosted runner with matching implementation SHA-256 and case results. Concurrent identical slot closure returned one evaluation and one replay, with one gap event. No alerts were delivered and no site probes were performed.
