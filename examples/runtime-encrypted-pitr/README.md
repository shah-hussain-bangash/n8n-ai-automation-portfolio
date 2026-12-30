# Authenticated encrypted backup and point-in-time recovery lab

The bounded fixture envelope uses Node's standard AES-256-GCM with per-object random 96-bit nonces, 128-bit authentication tags and authenticated version, backup set, kind, timestamp, key reference and length. Expected metadata and separately supplied random key are required to open an artifact. Authentication completes before plaintext is returned. Reject wrong key, corrupted envelope or mismatched scope; no real secrets are used. A 64 MiB limit bounds this example; it is not a production streaming encryption system.

Review-only retention holds recent objects (30 days), minimum three verified base backups, legal holds, restore-protected and unverified objects, and all transitive dependencies of retained artifacts. Inadequate verified base coverage holds everything; missing/duplicate/cyclic metadata is rejected. Candidates are not deleted; complete WAL chain catalog and verified recovery coverage are prerequisites for any real policy.

The hosted lab uses PostgreSQL 16.16 pinned by digest. It takes a physical base backup and archives WAL, verifies the base manifest, commits a known record, creates a named restore point, then simulates a later destructive transaction. Actual compressed base and WAL artifacts are stored as authenticated ciphertext in a private temporary directory with separate ephemeral key; decrypted artifacts alone rehydrate independent target volumes. The restored database must pause at the named point, retain the earlier record and exclude the later transaction. No secrets, backup files or WAL archives uploaded; only sanitized summary.

Run `node scripts/test_backup_envelope.js` (36 local checks), then `python -B scripts/check_runtime_encrypted_pitr.py` (24 planned PostgreSQL checks) on an isolated Docker-enabled host with the exact image.

Illustrative retention only; no automatic deletion, cloud/off-site store, KMS/rotation, independently signed catalog, production WAL completeness or production RTO/RPO, n8n integration or security acceptance. Temporary source and restore volumes contain plaintext by design. Never run these steps against a production cluster.

## Hosted verification

[60/60 checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52747538998) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-encrypted-backup-pitr.json) · [Report](../../docs/N8N_ENCRYPTED_BACKUP_PITR_2026-12-30.md). 36 local fixtures and 24 PostgreSQL checks, including authenticated storage of the actual base/WAL artifacts, native restore to the exact named point and cleanup.
