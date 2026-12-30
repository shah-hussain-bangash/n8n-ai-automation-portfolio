# Centralized workflow retry and recovery candidate

This inactive manual-trigger n8n workflow replays one bounded batch of fictional, already-classified operational events through a deterministic Code node. It does not call providers, automatically execute retries, persist anything, or deliver notifications.

## Illustrative policy

- Three attempts per generation, one approved recovery generation at most; 120-second claim lease.
- 60-second then 300-second delay; bounded rate-limit hints may extend that delay.
- Only timeout, rate limit and unavailable errors are automatically eligible for retry; authentication, permanent and unknown classifications go to dead letter.
- Non-idempotent operations with unknown outcome require reconciliation, even after lease expiry. A confirmed applied outcome resolves without resend; a confirmed not-applied outcome can be approved for recovery.
- Replay identity, immutable event projections, stable fictional job keys, single-use lease and approval identifiers, monotonic event clock, expiration detection and terminal-state guards. An invalid transition rejects the entire batch; no partial state returned.
- Output shows planned eligible work, dead letters, review-required items, observed expired leases, history and counts. It excludes raw exception text and extra input fields.

Run `node scripts/test_runtime_retry_recovery.js` from the repository root.

## Evidence and boundaries

54/54 local fixtures and 742 assertions passed. [Evidence](../../docs/evidence/2026-12-30/n8n-retry-recovery-candidate.json). Native n8n 3.7.7 runtime rehearsal passed 20/20 checks: 19 native executions, 171 terminal assertions and 19 complete local-output matches. The example consumes preclassified fixture events, not the actual n8n Error Trigger or production execution records. Approval strings are synthetic, not proof of authorization. Real durability, transactional claims, concurrency control, trusted timestamps, authenticated approval, provider idempotency and reconciliation, tenant-scoped keys, actual retry scheduling and dead-letter retention need connected implementation and separate verification. Prior runtime security gate remains open.

[Native evidence](../../docs/evidence/2026-12-30/n8n-retry-recovery-native.json) · [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52744021068) · [Verification report](../../docs/N8N_RETRY_RECOVERY_NATIVE_2026-12-30.md). Two failed attempts uncovered uppercase Code-node language metadata, corrected without changing the reducer or fixtures. A local static regression guard now checks both language identifiers.
