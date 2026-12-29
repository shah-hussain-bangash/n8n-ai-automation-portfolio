# Quota-aware file transfer reference

A fixture-only local Python/SQLite transfer reference for Project 42. It supplements the inactive n8n advisory workflow; neither the original public JSON nor production is modified. No real Google Drive connection or file access.

```mermaid
flowchart TD
  A["Synthetic manifest + allowed folder"] --> B["Deduplicated reservation"]
  B --> C["Shared quota gate"]
  C -->|Definite pre-write quota rejection| D["Bounded cooldown / hold"]
  C -->|Available| E["Stage exact byte ranges"]
  E -->|Uncertain| F["Reconcile offset + partial hash"]
  F --> E
  E --> G["Atomic local commit"]
  G --> H["Independent local destination readback"]
  H -->|Exact length + SHA-256| I["Verified"]
  H -->|Mismatch| J["Integrity failed / manual review"]
```

## Reference behavior

- Synthetic manifests bind an event, source ID, version, authorized fixture folder, byte count and SHA-256; a duplicate event with identical metadata is a replay, conflicts are held. Unique constraints prevent repeating a source version or exact content in the same destination. Legitimate duplicate content policies may differ in production.
- A definitive pre-write quota rejection imposes a shared cooldown across local jobs. Illustrative minimum delays are 30, 60 and 120 seconds; a supplied numeric Retry-After up to one hour can extend them. The third rejection holds the transfer indefinitely for review. No automatic retries run.
- Byte staging persists across restart in SQLite. Exact repeated chunks are idempotent; missing offsets, partial overlaps, conflicting bytes and manifest overflow are held. An uncertain attempt requires a matching supplied independent offset and partial hash before local staging can proceed.
- Only the exact manifest length and hash can commit; staging and simulated destination BLOB writes are transactional. A separate readback compares the actual stored bytes, folder and digest. Missing or modified data invalidates a prior verification and requires manual reconciliation.
- This is a local model for small fixture files (up to 1 MiB), not a Drive resumable upload client. It does not obtain actual provider retry headers, session offsets, credentials, file IDs or quota metrics. A real integration requires a trusted clock, provider-specific quota scope and response handling, a shared persistent store, authorized folder mapping, actual remote readback and approved test scope. No production upload, retry, deletion, or quota change occurs.

## Reproduce

```sh
python3 test_transfer_ledger.py
```

Standard library only. Each case creates and removes a disposable local SQLite database. The suite uses actual 26-byte synthetic binary data, deliberately corrupted fixtures and concurrent local transactions. No customer files or live provider calls.

## Verified evidence — 29 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-29/drive-transfer-reference.json) · [Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52519590879). All 29 cases passed locally and in GitHub Actions with matching implementation fingerprints and exact case results. A 26-byte fictional file matched the expected SHA-256 after commit and separate local readback; corruption and missing destination cases failed closed. Zero real Drive writes or external requests.
