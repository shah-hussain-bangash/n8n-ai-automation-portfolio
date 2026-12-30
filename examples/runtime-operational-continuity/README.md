# Operational-state disaster recovery and continuity laboratory

Extends the earlier n8n database/credential backup exercise to the exact audit outbox and durable retry queue schemas and their restricted application permissions.

Two independently provisioned disposable PostgreSQL 16.16 containers have no network or published ports. A single custom-format logical dump spans both schemas. The harness validates its scope, size and SHA-256 digest, rejects corrupted or truncated input, tests native transactional restore failure, restores to a separate server and compares nine tables, schema/table/function ownership and ACLs, security-definer definitions and persisted state.

The synthetic source includes completed, pending, retry-wait, leased non-idempotent and dead-letter jobs plus a simulated alert receipt without acknowledgement. A post-backup source write demonstrates a recovery-point gap. Restoration does not start dispatch: an explicit fixture reconciliation sequence expires the uncertain lease, requires review, resolves confirmed-applied work without resend, recovers eligible work and reconciles the simulated receipt. Separate roles and distinct randomly generated passwords are independently provisioned; cluster globals are not copied. Dump and credentials never leave disposable memory/storage; only summary evidence is published.

Run `python -B scripts/check_runtime_operational_continuity.py` in a Docker-enabled disposable fixture environment. Planned checks: 46.

The self-generated digest is an integrity check, not independent authenticity or encrypted storage. No production backup, real provider acknowledgement, WAL/PITR, off-site storage, encryption/key escrow, real RTO/RPO, workload scale, n8n restore or security acceptance. Dispatch must remain frozen during any real recovery until authenticated approval and external side effects are reconciled. The previous credential-restoration evidence is separate.

## Hosted verification

[46/46 checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52746825186) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-operational-continuity.json) · [Report](../../docs/N8N_OPERATIONAL_CONTINUITY_2026-12-30.md). First attempt passed 17 checks before raw ACL representation differed; effective ACL normalization resolved the harness comparison. No grants changed. All restored records, permissions, continuity reconciliation and cleanup passed.
