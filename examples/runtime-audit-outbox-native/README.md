# Native PostgreSQL outbox integration lab

Two inactive manual-trigger workflows exercise the previous incident reducer and transactional outbox through actual n8n PostgreSQL nodes, with parameterized queries. The test generates fictional credentials, imports them into a temporary n8n SQLite state, then runs on a private internal Docker network against a disposable PostgreSQL database. Credentials in exports are placeholder references only; do not import these into a live instance. The simulated receiver writes a receipt table, not a network notification.

Non-login schema owner, distinct ingest and worker logins, no table grants, PUBLIC function execution revoked, narrowly granted security-definer functions with explicit search paths. Tests check expected privilege denials and stored results. No production roles, certificate-based database TLS, secret vault, actual receiver or production acceptance tested. The fixture database transport is private but not TLS-encrypted. Retention, authorization of input collectors, and external provider receipt/idempotency requirements remain open.

## Hosted verification

[25/25 checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52741052105) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-audit-outbox-native-postgres.json) · [Report](../../docs/N8N_AUDIT_OUTBOX_NATIVE_POSTGRES_2026-12-30.md). The first two runs failed on direct credential import; the third reached 24/25 before a fixture-only search-path correction. All workflows stayed inactive and temporary state was removed.
