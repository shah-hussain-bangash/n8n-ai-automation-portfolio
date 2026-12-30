# Offline Drive File Routing and Quota Guard (Project 42)

## Purpose

Review fictional file-created metadata from multiple authorized folders and defer all eligible transfer candidates when the supplied provider state reports quota exhaustion. This is distinct from [Project 28](../crm-backup-file-receiver/README.md)'s inbound backup-file receipt and [Project 05](../../workflows/05-ai-video-generation/README.md)'s generated-media delivery.

## Source review and evidence

A published construction-file routing design included eight file-created triggers, spreadsheet lookup, merging and download/upload components. A related alternate design had one deactivated file-created trigger and no saved executions. The two latest inspected saved runs of the published design failed at the file-created trigger with a Drive API requests-per-minute quota error, so no file transfer was demonstrated. See [sanitized execution review](../../docs/evidence/2026-12-29/drive-trigger-quota-review.json). Slack/notification operations were excluded.

## Trigger, inputs and workflow steps

Manual only. Supply a synthetic fixture to the Code node: `fixtureOnly: true`, `allowedFolders` (up to 50 fictional fixture IDs), `events` (up to 100 fictional event/file/folder IDs and event type), and a caller-supplied `providerState` of available, quota_exceeded, forbidden or unknown. The bare trigger is rejected unless fixture inputs are supplied.

1. Validate fixture scope and input bounds.
2. Deduplicate identical event or file metadata; reject conflicting replays.
3. Exclude non-file-created or non-allowlisted events.
4. Classify quota deferral separately from permission or unknown-provider holds.
5. Return review-only decisions; no automatic retries, transfers or writes.

## Integrations, setup and outputs

This independent illustrative example uses Manual Trigger and Code nodes, not Drive or any real provider. It does not retrieve metadata, persist deduplication between runs, inspect file contents, implement retry timing, or determine current quota. No personal data, folder IDs or credentials are included. Keep [workflow.json](workflow.json) inactive and import only into a disposable instance if desired; the [native n8n rehearsal](../../docs/evidence/2026-12-29/reliability-native-n8n.json) verified the inactive round-trip import, rejection of bare input, and available/quota-exhausted decisions in temporary seeded copies. No connected provider behavior was tested.

Run the verified local checks:

```sh
node test-fixtures.mjs
```

[Validation report](validation.json) records 15 passing exact Code-node and structural checks, including bounded inputs, quota/permission distinction, duplicate conflicts and no transfer or write. Original source JSON was not obtained; this is not a sanitized direct export.

## Production follow-up

Review authorized Google Cloud quota usage and trigger polling configuration, coordinate retry/backoff and avoid duplicate event polling. Verify least-privilege credentials, folder mapping and one isolated synthetic transfer before seeking approval for any production change. Do not treat the alternate deactivated design as a verified repair. No live calls, transfers, quotas or schedules were changed.

## Supplemental quota-aware transfer reference

[Local reference and tests](transfer-reference/README.md). This separate synthetic Python/SQLite implementation extends the advisory gate with durable duplicate reservations, shared cooldown, byte staging, uncertain-transfer reconciliation and destination SHA-256 readback. It does not connect to Drive or change the original inactive n8n example.

[29/29 verified local and hosted cases](../../docs/evidence/2026-12-29/drive-transfer-reference.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52519590879). Byte staging persisted across a restart, concurrent duplicate reservations produced one accepted operation, uncertain partial outcomes required reconciliation, and actual local destination corruption invalidated verification. No Drive integration or production repair was performed.

### Read-only polling configuration follow-up

[Verified review](../../docs/evidence/2026-12-29/drive-polling-configuration-review.json) of the published Google Drive Construct Update and unpublished Google Drive Update: eight individual Every Minute rules in the published workflow use one displayed credential label; the alternate trigger is disabled. A hypothetical five-minute cadence reduces configured poll frequency by 80%, but actual quota requests, provider limits, backlog recovery and transfer integrity must be measured before any approved repair. This inactive example and production remained unchanged.

## Extended quota-aware transfer planning candidate

[Inactive n8n candidate](transfer-planning-candidate/README.md) · [62/62 local fixture checks](../../docs/evidence/2026-12-30/drive-quota-transfer-planning-candidate.json). Explicit per-scope budgets, freshness, deterministic preview, safe route constraints and declared readback/ledger comparison. Complements the separate durable local transfer reference; no actual byte transfer, live Drive or production change. [Native evidence](../../docs/evidence/2026-12-30/drive-quota-transfer-planning-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52714566794). 22/22 native checks (one inactive import and twenty-one executions, including four rejected inputs), 223 recorded terminal assertions and 62/62 local tests repeated in CI. Disposable n8n 2.50.6; no actual bytes, Drive API calls, quota reservation, transfers, writes or deletion. Runtime dependency and action deprecation warnings require separate review.
