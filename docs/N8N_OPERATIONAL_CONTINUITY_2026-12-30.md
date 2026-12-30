# Operational state backup and disaster recovery — 2026-12-30

**46/46 verified checks passed** in the [hosted rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52746825186). [Permanent evidence](evidence/2026-12-30/n8n-operational-continuity.json).

Two independent PostgreSQL 16.16 servers with no network ports, separately generated credentials and pre-provisioned roles. One logical custom-format snapshot of the exact audit and retry schemas. Damaged archive and scope/digest rejection, native truncated-restore rollback, clean target restore, all nine table contents and effective schema/table/function ACLs, owners and definitions matched. The preliminary run reached 17/46 before the ACL comparison; normalization of equivalent default ACL representation enabled the successful rerun without changing grants.

The fixture source had five job states plus a simulated receipt whose acknowledgement was lost. A write after the backup remained only on the source, demonstrating a synthetic recovery-point gap. Explicit fixture reconciliation recovered pending/retry/dead-letter work; ambiguous non-idempotent work required review and confirmed-applied reconciliation without resend. The restored simulated receiver retained one receipt despite re-claim. Five jobs succeeded, seven attempts settled, two dead letters reconciled; the source remained untouched by recovery. Temporary containers and volumes removed.

Observed small-lab timings: backup 0.114s; restore command 0.103s; restore and reconciliation 1.916s. These timings are not production RTO/RPO estimates.

No archives, plaintext credentials or role globals published. The digest manifest is self-generated, not a signature. No encrypted/off-site storage, WAL/PITR, real provider side-effect verification, production approval, connected n8n restore or production security acceptance. Prior production vulnerability gate remains open. Earlier n8n database/credential restore is a separate rehearsal.
