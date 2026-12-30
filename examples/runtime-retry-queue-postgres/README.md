# Durable PostgreSQL retry queue reference

Disposable reference schema implementing the prior fixture reducer's retry policy: three attempts, 60/300-second delays, rate-limit hints up to 3600 seconds, 120-second leases, and at most one recovery generation. This is a separate database implementation, not a deployment or migration.

- Enqueue identifies exact replay and rejects conflicting intent.
- Transactional claims select eligible work using `FOR UPDATE SKIP LOCKED`; a permanent unique lease identifier fences stale workers.
- Settlement records an immutable completion decision, exact replay is a no-op and conflicts are rejected. Claim, settlement, and dead-letter creation are atomic.
- Ambiguous non-idempotent operations require review; confirmation of prior success resolves without another attempt. Recovery retains original job identity and history.
- Explicit fixture timestamps, synthetic worker and approval identifiers, no actual providers. No caller is authenticated by these identifiers.

The isolated test harness uses pinned PostgreSQL 16.16 (no network or published ports) and checks 73 scenarios including real competing workers, an independently held row lock, contested tokens, rollback, and persistence through container restart. Run `python -B scripts/check_runtime_retry_queue_postgres.py` on a disposable Docker-enabled machine after pulling the exact image specified in the harness.

Application permissions and production-safe clock sourcing, tenant scoping, real provider idempotency, retention, backup/restore, TLS, connected n8n execution, authentication and security acceptance remain separate requirements. The schema revokes PUBLIC access; the harness uses the disposable database administrator. Never run this schema in a production database as-is.

## Hosted verification

[73/73 PostgreSQL checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745007576) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-retry-queue-postgres.json) · [Report](../../docs/N8N_RETRY_QUEUE_POSTGRES_2026-12-30.md). The preceding 54/54 reducer tests also passed. Queue state survived a disposable database container restart; cleanup succeeded.
