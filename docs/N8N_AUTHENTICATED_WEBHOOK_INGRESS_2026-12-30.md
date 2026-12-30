# Authenticated webhook ingress reference — 30 December 2026

[Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52755783143) · [Permanent evidence](evidence/2026-12-30/n8n-authenticated-webhook-ingress.json)

**59/59 real loopback HTTP and SQLite checks, 442/442 assertions**, repeated locally and in CI. Exact raw-body HMAC-SHA256 with authenticated source/key/event/timestamp binding; strict 4096-byte request ceiling, 300-second timestamp window, method/route/content type/framing checks, schema and 512 UTF-8 byte plain-text limits before receipt. Duplicate and conflicting authenticated receipts are rejected in one SQLite transaction. A 12-request concurrency test creates one receipt and rejects 11 duplicates; receipt persists across server restart, key ID changes preserve replay scope, separate authorized sources retain isolated receipt IDs. The database stores hash and receipt metadata, not raw body. Store failure and capacity return 503; no dispatch.

No public binding, provider-specific integration, secret rotation/revocation, actual n8n forwarding, TLS, distributed rate limits, retention, full HTTP proxy validation or production deployment. Python HTTP server is lab-only, not hardened production ingress. Five HIGH findings remain unresolved, production decision NO-GO.
