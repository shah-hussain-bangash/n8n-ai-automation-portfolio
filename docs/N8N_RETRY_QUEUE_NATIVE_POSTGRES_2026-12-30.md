# Native n8n PostgreSQL retry queue integration — 2026-12-30

**43/43 checks passed**: 16 network/role/privilege checks, one inactive import/export check for 24 workflows, 19 native executions including two expected rejections, and seven final database assertions. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745645695) · [Permanent evidence](evidence/2026-12-30/n8n-retry-queue-native-postgres.json).

The five inactive manual-trigger templates call parameterized PostgreSQL nodes with restricted logins. Exact prior durable queue schema installed under a non-login owner; sensitive internal functions and tables inaccessible to application users. Worker identity binds to the authenticated session and a second worker cannot settle the first worker's lease. The reaper and recovery roles are independently restricted. PUBLIC cannot execute queue functions; worker cannot create schema or temporary objects.

End-to-end lab: job submission and replay, claim, wrong-worker rejection, transient retries and early-claim suppression, dead-letter exhaustion, authorized fixture recovery, success, expired non-idempotent lease review, rejected unsafe recovery and prior-applied reconciliation. Both jobs succeeded; five distinct attempts settled; two dead letters reconciled; one job resolved without resend. Cleanup passed.

Pinned n8n 3.7.7, PostgreSQL 16.16 and baseline n8n 2.50.6 credential bootstrap. Synthetic credentials, timestamps and approval identifiers; internal network is not TLS. No actual provider actions, live scheduling, real approval authentication, tenant scoping, production RBAC/TLS or security acceptance tested. Prior vulnerability gate remains open.
