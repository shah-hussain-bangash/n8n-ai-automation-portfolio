# Native n8n PostgreSQL retry queue laboratory

Five inactive manual-trigger workflows use parameterized PostgreSQL 2.9 nodes to submit queue jobs, claim and settle leases, expire a lease and reconcile dead letters. The original PostgreSQL reference schema is installed under a non-login owner. Separate submit, worker A/B, reaper and recovery logins have only specific security-definer API privileges; internal queue functions and tables remain inaccessible. Worker identity is tied to the authenticated database session, not supplied by workflow payload.

The harness runs 43 checks in an internal Docker network: permission denials, round-trip of inactive workflows, 19 native execution scenarios (including two expected rejections), and actual stored rows. All credentials are randomly generated disposable values; checked-in references are fictional. It bootstraps credentials with the pinned n8n 2.50.6 image and executes the exact pinned n8n 3.7.7 image. PostgreSQL 16.16 is pinned by digest. No production integration, actual provider work, or real scheduling.

Fixture timestamps and approval IDs are deliberately injected for deterministic tests. This is not a production authorization design: use trusted database clocks, proper approval authorization, tenant scoping, certificate-based TLS, secret storage, provider idempotency/reconciliation, retention and deployment security review before production. Internal network does not provide TLS. Never import into a live instance.

## Hosted verification

[43/43 checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745645695) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-retry-queue-native-postgres.json) · [Report](../../docs/N8N_RETRY_QUEUE_NATIVE_POSTGRES_2026-12-30.md). Native 19 scenarios (two expected rejections), 24 inactive round-trip workflows and seven stored-row reconciliation checks passed; cleanup succeeded.
