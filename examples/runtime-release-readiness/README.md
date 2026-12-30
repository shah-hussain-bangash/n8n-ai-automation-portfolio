# Runtime release readiness and rollback

Release decision: **NO-GO**. Five HIGH findings remain on the previously scanned restricted CI image. No upstream compatible full remediation verified. The read-only gate reconciles historical evidence, rejects HIGH/CRITICAL/UNKNOWN findings, mismatched image IDs, incomplete regression coverage, stale evidence and unverified control records. A synthetic eligible case is never a deployment authorization. Evidence URLs and reviewer fields are structurally checked, not independently authenticated.

The hosted rollback job copies an offline SQLite state from pinned official n8n 2.50.6 to an isolated official 3.7.7 container, then restores the original snapshot into a clean 2.50.6 directory. It checks byte equivalence, database integrity, inactive workflow configuration and terminal output. No direct downgrade of a migrated DB, no external network in containers, no saved database/configuration artifact. This tests one synthetic workflow, not the CI derivative or live credentials.

Production plan (not executed):
1. Inventory deployed version, digest, database, storage, credentials, schedules, integrations and users.
2. Resolve security gate on exact deployment artifact; independently verify controls and connected acceptance.
3. Establish owner-approved RPO/RTO, maintenance window, encrypted backups and credential-key recovery, restore in isolated PostgreSQL staging.
4. Validate TLS, egress allowlists, authenticated access, least privilege, monitoring, alerting and audit logging.
5. Pause triggers and workers under approved change control, take consistent backups and verify restore before migration.
6. Abort on integrity failures, lost schedules or credentials, migration errors, security-gate failure or service health regressions. Restore prior runtime **and its matching pre-migration backup**, with documented recovery acceptance. Never point the old runtime at a migrated database.
7. Resume only after independent operations/security approval. No deployment code is supplied here.

[Policy inputs](controls.json) · [Upstream manifest review](upstream-review.json) · [Hosted workflow](../../.github/workflows/runtime-release-readiness.yml).
