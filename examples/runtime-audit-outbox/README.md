# Centralized audit and transactional alert outbox

Disposable PostgreSQL reference, integrated with the exact previous incident reducer by an isolated test adapter. The reducer is executed locally with synthetic data, not on a connected n8n runtime in this phase.

The batch ledger, immutable sanitized event rows, checkpoint version and alert decisions are committed as one transaction. Batch IDs and event IDs are unique; the checkpoint is compared to persisted history; duplicate identical batches are no-ops and conflicting or stale writes fail. The trusted reducer determines the threshold and alert transitions; the SQL layer checks shape and event linkage, not the full threshold algorithm independently.

The worker claims a bounded lease using row locking, fences stale attempts, schedules 60/120-second retries, and creates one escalation record after the third failed/expired attempt. A simulated idempotent receiver returns one receipt per alert key, including a crash between receiver acceptance and database acknowledgement. Resolutions wait until their opening is sent or dead. The receiver has no network connector. No real notifications are sent; no exact-once guarantee for external providers.

Production remains blocked: separate least-privilege roles and authorization, trusted checkpoint/collector identity, transactional application adapter, actual n8n PostgreSQL connector and provider idempotency contract, retention, scaling, backups, monitoring and independently reviewed thresholds remain required. Do not run the sample schema against a production database.
