# Central audit and transactional alert outbox — 30 December 2026

**47/47 PostgreSQL reference checks passed.** [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52737956358) and [portfolio integrity gate](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52737956306). PostgreSQL 16.16, exact pinned image. The existing 40 reducer fixtures and three chained local reducer batches also passed in the hosted run.

| Verified control | Evidence |
| --- | --- |
| Atomic checkpoint, events and outbox | 3 committed batches and 4 audit rows |
| Invalid input and rollback | Conflicting replay, stale version, raw field and tampered projection rejected; no partial rows |
| Concurrent claiming and lease fencing | One claimant for one eligible alert; old worker cannot acknowledge reclaimed lease |
| Simulated receiver and lost acknowledgment | One receipt, same idempotency key survives retry |
| Retry and escalation | 60/120 second delays; third failed or expired attempt creates one escalation each |
| Database restart | 3 alerts, 1 receipt, 2 escalation records and original audit history persisted |

Initial schema-installation attempts failed because SQL dollar-quote delimiters were malformed. They are preserved as failed evidence; the final run used the corrected schema. No notifications or external providers contacted, cleanup successful. The database was accessed by a test administrator; append-only enforcement against application roles, production RBAC and real provider receipt/idempotency behavior remain unverified. The exact local reducer generated decisions; this is not a native n8n PostgreSQL connector integration. The five remaining HIGH findings still block production acceptance.

[Schema and reference](../examples/runtime-audit-outbox/) · [Evidence](evidence/2026-12-30/n8n-audit-outbox-postgres.json).
