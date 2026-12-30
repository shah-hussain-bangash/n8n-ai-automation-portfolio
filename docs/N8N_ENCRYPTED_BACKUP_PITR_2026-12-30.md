# Authenticated backup, retention and PostgreSQL PITR — 2026-12-30

**60/60 checks passed:** 36 local encryption/retention cases repeated in CI and 24 independent PostgreSQL physical recovery checks. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52747538998) · [Permanent evidence](evidence/2026-12-30/n8n-encrypted-backup-pitr.json).

AES-256-GCM with authenticated backup metadata, separate ephemeral key and per-object nonce. Actual compressed physical backup and WAL archives stored in a 0700 temporary directory with 0600 envelope files. Wrong key, wrong scope, altered ciphertext and authentication-tag changes rejected. No plaintext output on tampered WAL. Retention policy is review-only; 30-day window, minimum three verified base backups, legal/restore holds, unverified objects and dependency preservation. Missing/cyclic inventory rejected.

PostgreSQL 16.16 pinned by digest. Native pg_basebackup, pg_verifybackup, archived WAL, named restore point and independent rehydration from authenticated artifacts. Recovered source baseline and the post-backup/pre-target commit; excluded post-target damage; target paused read-only, source unchanged. Temporary volumes and encrypted storage removed. Fixture backup 0.232s; restoration/replay 2.571s, not production recovery objectives.

No production data, real backups, off-site object store, persistent key management, production retention or deletion, workload-scale RTO/RPO, operational n8n restore or security acceptance. Temporary source and recovery databases necessarily contain plaintext. Existing high-severity runtime security gate remains open.
