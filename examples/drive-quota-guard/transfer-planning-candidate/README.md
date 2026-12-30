# Project 42 — Quota-aware transfer planning and integrity review

Independent inactive n8n candidate extending the [offline routing example](../README.md) and complementing the [local Python/SQLite transfer reference](../transfer-reference/README.md). This workflow plans **fictional** metadata-only transfers; it never downloads, uploads, copies, deletes, reserves real quota or writes a ledger.

## Reproduce

Import [workflow.json](workflow.json) into disposable n8n, keep inactive, and seed exactly one input item with [sample-input.json](sample-input.json). The bare trigger rejects missing input. Run `node test-fixtures.mjs` for local exact Code-node checks.

```mermaid
flowchart LR
 A[Fictional event manifests] --> B[Validate route and event identity]
 B --> C[Deduplicate or hold conflicts]
 C --> D[Reconcile declared transfer ledger]
 D --> E[Check shared quota scope and freshness]
 E --> F[Budget candidate requests and bytes]
 F --> G[Human review only]
 D --> H[Integrity or uncertain outcome hold]
```

## Input and policy contract

- Exactly one synthetic batch with fixture ID and UTC-second observation cutoff.
- Up to 50 unique route mappings: fixture source/destination folders, quota scope, 1–1,000,000,000 byte per-file maximum and explicit allowlisted MIME types. Source/destination equality and route chains or loops are rejected.
- Up to 50 unique quota snapshots: available, quota_exceeded, forbidden or unknown state; nonfuture observation timestamp, integer request/byte budgets, numeric retry delay 0–3,600 seconds. Nonexhausted state requires zero retry delay. A missing or >5-minute-old snapshot holds a candidate.
- Up to 1,000 fictional metadata events: fixture event/file/version/folder IDs, file_created or other, MIME label, byte length, lower-case declared SHA-256. Identical event replay and repeated file/version manifest are counted separately; conflicting event IDs reject the batch, conflicting file/version manifests hold that identity. Non-created events are excluded.
- Required ledger of at most 1,000 unique fixture file/version records. Pending or uncertain records cannot be resubmitted. A verified record requires declared expected bytes/hash and destination plus declared readback bytes/hash/folder. Only matching fields produce alreadyVerified; discrepancies produce integrityHold. **No actual bytes or remote readback are inspected.**
- Available candidates reserve an illustrative three request units plus expected bytes **within this preview only**, in stable file/version order, sharing budget per scope. Insufficient budget defers. Quota-exhausted state yields review-not-before at the later of the supplied cutoff or snapshot time plus max(30s, retry delay); it remains deferred even when that time is reached until fresh evidence is provided. No automatic retry, scheduling, deletion or transfer.

Results reconcile all event identities, manifest dispositions and planned request counts. Candidate metadata includes fixture destination and expected byte/hash declarations. Extra filenames, URLs, file bodies and event IDs are excluded from decisions. All decisions require human review.

## Verification and limitations

[62/62 local synthetic checks](../../../docs/evidence/2026-12-30/drive-quota-transfer-planning-candidate.json) passed against the exact exported Code node. Tests include quota budget and freshness boundaries, route loops, ledger integrity and replay handling, unknown/forbidden providers, manifest validation and privacy.

The three-request estimate, five-minute freshness window, deterministic order and minimum retry delay are independent illustrative policy choices, not Google Drive quota accounting. The source version is a fixture key: different versions and distinct source identities with the same digest are separate; cross-run content deduplication requires the durable local reference or a separately approved persistent provider implementation. MIME and hash fields, quota data and readback evidence are caller declarations; content validation and API responses must be independently verified. No real Google Drive integration, quota repair, transfer, persistent reservation or production security acceptance is established.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/drive-quota-transfer-planning-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52714566794). 22/22 native checks (one inactive import and twenty-one executions, including four rejected inputs), 223 recorded terminal assertions and 62/62 local tests repeated in CI. Disposable n8n 2.50.6; no actual bytes, Drive API calls, quota reservation, transfers, writes or deletion. Runtime dependency and action deprecation warnings require separate review. The original was imported inactive, and each execution retained the exact terminal Code node. Independently calculated workflow and code fingerprints match hosted results. Readback and quota evidence remains supplied fictional metadata, not independently retrieved provider measurements.
