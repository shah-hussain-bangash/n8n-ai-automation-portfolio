# PostgreSQL disaster recovery rehearsal

This CI-only lab uses independently provisioned PostgreSQL 16 containers on an internal Docker network, exact official n8n 2.50.6 and 3.7.7 images, one inactive published synthetic workflow, and a random fictional HTTP Basic credential. The database image's resolved digest is recorded at execution; its pull tag is not pinned across runs.

The checks cover non-superuser login, encrypted credential persistence, logical backup, a truncated archive rejection, clean restore to a separate server, original-key recovery, wrong-key rejection on a separate database, candidate forward migration on another database, and preservation of the original and clean restore. Credential exports are compared only in the ephemeral lab; the plaintext export is deleted and no secrets, dump, configuration, or output containing credentials are uploaded. Only sanitised summary JSON is archived. The lab is not a production backup procedure.

## Production gates (not executed)
- Inventory all data stores and binary data, key vault references, database roles, extensions, schedules and connected dependencies.
- Quiesce write activity or establish a consistent backup strategy; document recovery-point and recovery-time objectives.
- Store encrypted database backups and the key recovery mechanism separately in controlled storage with access logging and retention.
- Test point-in-time recovery, role/permission restoration, TLS, and credential recovery with approvals in an isolated environment.
- Validate the exact remediated production artifact, connected workflows and security acceptance before approving release; the existing five HIGH findings remain blocking.
- Do not downgrade a migrated database in place.

References: [n8n CLI](https://docs.n8n.io/hosting/cli-commands/), [encryption key](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/), [PostgreSQL pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html), [pg_restore](https://www.postgresql.org/docs/current/app-pgrestore.html).

[Hosted test](../../.github/workflows/runtime-postgresql-recovery.yml).
