# PostgreSQL durable retry queue — 2026-12-30

**73/73 database checks passed** in the [hosted rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745007576); 54/54 previous reducer fixture checks repeated. [Permanent machine-readable evidence](evidence/2026-12-30/n8n-retry-queue-postgres.json).

PostgreSQL 16.16 by pinned image digest; isolated temporary database, no published ports or network, no provider operations and cleanup verified.

- Transactional enqueue, replay conflict rejection, bounded backoff including rate limits and leases with unique fencing tokens.
- Eight competing worker connections for four jobs, four unique claims and four terminal completions. An independently held oldest-row lock was skipped; the job was claimable after release.
- Competing settlements and same-token claims: only one commit, without partial claim. Wrong/stale/late acknowledgements rejected.
- Atomic rollback of claim and dead-letter settlement; restart preserved job, attempt and dead-letter state and exact replay behavior.
- Ambiguous non-idempotent work held for review; approved reconciliation preserves original identity and historic dead letters.

Fictional fixed clock, three attempts, 60/300-second retry delay, 120-second lease and one recovery generation are illustrative. No real provider, persistent production queue, authenticated approval, production clock, n8n connector, production credentials, RBAC, TLS, security acceptance or deployment tested. Prior runtime vulnerability gate remains open.
