# Native n8n PostgreSQL audit and outbox verification — 2026-12-30

Result: **25/25 checks passed** in [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52741052105). Disposable PostgreSQL 16.16, n8n 3.7.7 pinned by digest, 2.50.6 credential bootstrap in disposable SQLite state. No production changes or actual notifications; cleanup passed.

- 11 network, role, and privilege assertions.
- Exact prior reducer and inactive round-trip import/export.
- Native ingestion and replay, recovery, lost acknowledgement, retry receipt deduplication and resolution delivery.
- Final persisted outbox and audit history reconciled.

The initial two attempts failed at credential import after 12 checks. The third passed 24 checks but omitted the fixture SQL search path for the final history query; a harness-only correction produced the final successful run. Earlier failed runs remain recorded in the [evidence JSON](evidence/2026-12-30/n8n-audit-outbox-native-postgres.json).

Templates remain inactive and use placeholder credentials. Database TLS, production RBAC, actual provider delivery, and production acceptance are not verified. Previously identified high-severity runtime dependency findings remain an unresolved production gate.

[Inactive workflow lab](../examples/runtime-audit-outbox-native/README.md).
