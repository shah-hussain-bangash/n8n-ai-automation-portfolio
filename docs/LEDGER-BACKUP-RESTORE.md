# Offline ledger backup and quarantined restore

This is a local recovery feature for the enquiry SQLite ledger. It does not access company hosting, back up Odoo, deploy a service or send messages.

## Create a consistent snapshot

Create a private destination directory such as `.private-recovery/` outside publication artifacts. That directory is ignored by Git. With the disposable rehearsal running:

```text
python scripts/enquiry_backup.py backup .local-web-crm/requests.sqlite .private-recovery/ledger-backup.sqlite
```

The tool opens the source read-only and uses SQLite's backup API, including committed data still in a WAL file. It checks database integrity, then publishes a new destination without replacing existing files. Source and destination must differ. The destination filesystem must support same-directory hard links; unsupported filesystems fail without replacing another file.

Retain the returned SHA-256 in a trusted private run record with the backup time and source revision. Checksums detect differences; they do not encrypt or independently authenticate the backup. Real ledgers can contain contact data and draft content. Keep them access-controlled and out of GitHub; this repository's tests use synthetic data only.

## Restore to a new offline destination

Stop intake and outbound workers before planning recovery. Never replace an active SQLite file or automatically start a restored ledger.

```text
python scripts/enquiry_backup.py restore .private-recovery/ledger-backup.sqlite .private-recovery/ledger-restored.sqlite --expected-sha256 EXPECTED_BACKUP_SHA256
```

The restore validates the expected checksum against the source and copied snapshot, checks integrity, and adds a persistent recovery-quarantine marker. Processing enquiry claims and pending/approved/claimed outreach drafts become `unknown`. Accepted provider receipts remain recorded. The source backup and original ledger are not changed.

`Ledger` refuses to open a quarantined restoration for application use. There is intentionally no automatic release command. Offline inspection can use a read-only SQLite viewer, but application startup must remain blocked until an operating owner has reconciled the recovery point against external CRM/provider records and authorized an appropriate recovery migration.

## Why the quarantine is mandatory

An older backup can omit an entire enquiry or delivery created after its snapshot. Preserving the states inside that backup cannot recover absent transactions. Replay against the stale copy could therefore duplicate remote work. The tests explicitly demonstrate a newer request absent from an older backup, and verify that application startup stays blocked.

A successful integrity check is not evidence that all remote actions are represented. Before any future release, determine the backup time, account for later CRM changes and provider attempts/receipts, preserve unknown outcomes and verify the chosen recovery topology. No production recovery-point or recovery-time objective is measured here.

## Reproduce the synthetic checks

```text
python -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
```

The recovery tests cover an online WAL snapshot, retained accepted receipt, a held processing request, an approved-but-unsent draft, a stale backup missing later work, checksum and overwrite rejection, and missing/corrupt sources. All fixtures use temporary local databases and controlled senders. Existing enquiry and approval tests run alongside them.

Company deployment, encrypted backup storage, scheduled backups, authenticated operator access, Odoo/provider recovery and a real operating-owner acceptance remain separate work.
