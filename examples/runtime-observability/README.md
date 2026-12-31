# Operational metrics and incident lifecycle — isolated candidate

Install schema.sql after the distributed rate, atomic receipt, outbox and dead-letter review schemas in a **fresh private fixture only**. Run `python3 -B scripts/check_runtime_observability.py` with the pinned PostgreSQL image already present. The hosted workflow executes earlier fixture regressions first.

- Fixed aggregate scope: all, CRM, SEO and support; counts reconcile to receipt and outbox state. No raw payloads, event IDs, signatures or lease tokens exposed.
- Illustrative 10-second confirmation objective: confirmed within 10s inclusive is on time; unresolved older than 10s is a breach. Unresolved within the deadline is excluded from the eligible denominator, even if already dead-lettered; dead-letter incidents still open immediately. Empty denominator is unknown, not healthy. All-time fixture cohort, not a production rolling SLO or destination timestamp. Basis points use integer truncation.
- Four incident categories: overdue unresolved, dead letter, stale lease and expired review. One global incident per category and active generation; polling persists unique open/resolution transitions and reopens at a new generation. Only observed snapshots are represented, not incidents occurring between polls. No outbound dispatch.
- Separate monitor and reporter privileges; reporter cannot poll or mutate incidents, but snapshot updates the monotonic worker-clock watermark. Database/clock failure raises rather than returning a healthy report. Pinned private database, fictional inputs, simulated clock and fixture destination.

Not an active n8n workflow, a migration of populated storage, a real monitoring service or external notification integration. No rejection/traffic rate, latency percentile, dashboard, live SLA, security clearance or production acceptance. Existing production workflows remain unchanged; release remains NO-GO.

## Hosted verification

[Successful run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52915226196) · [Permanent evidence](../../docs/evidence/2026-12-31/n8n-operational-metrics.json). 254 earlier fixture regressions + 39 new operational checks = 293/293. Four accepted, three confirmed; two on-time, one late and one unresolved overdue. Ten exact open/resolution transitions and two active incidents at the final snapshot. Database cleanup passed. Previous native n8n integration suites were not rerun by this job.
