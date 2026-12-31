# Distributed quota coordination (private fixture only)

Two independent OS gateway processes bind ephemeral localhost ports. The existing authenticated ingress and rate-limited HTTP handler call a shared PostgreSQL coordinator instead of the single-host SQLite rate ledger. Each gateway uses its own local fixture receipt store; this phase does **not** solve cross-instance receipt deduplication.

The coordinator serializes decisions on one locked policy row in a transaction, enforcing both 3-per-source and 6-global rolling ten-second limits. Only scope and admission time persist. The authenticated database role can execute a restricted function but cannot directly modify or read the tables, supply admission time, or override the clock. The ordinary path uses database time; deterministic boundary tests use an owner-only fixture clock. Both gateways deny if the database is unavailable, locked or moves backward. No automatic retry or local-budget fallback.

CI uses a pinned disposable PostgreSQL container with no external network or published port and random fixture credentials. The adapter runs psql through local Docker exec for this rehearsal only; it is not a deployable network client. The test checks two separate process identities, concurrency, exact local receipt totals, gateway restart, actual coordinator restart, lock timeout, role restrictions and database-clock mode. No live n8n forwarding in this phase.

Illustrative quotas only. No multi-host transport, connection pooling, production TLS, database failover/replication, regional latency, high-load capacity, distributed idempotency or production acceptance. A single serialized policy row is a potential bottleneck and the shared database is a failure domain. Quota is charged before local receipt claim; it may remain charged on downstream failure. The existing dependency release gate is NO-GO.

## Hosted verification (2026-12-31)

31/31 shared coordinator checks plus 101/101 HTTP regression checks (681 assertions). Two independent gateway processes and actual private PostgreSQL; each six-request concurrent case admitted three and throttled three; 16 total local fixture receipts. Coordinator stop/restart, clock and lock failures, role restrictions and cleanup passed. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52905155551) · [Permanent evidence](../../docs/evidence/2026-12-31/n8n-distributed-rate-coordinator.json).
