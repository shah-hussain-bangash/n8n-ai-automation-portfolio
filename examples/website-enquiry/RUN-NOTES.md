# Local verification notes · 16 December 2026

Environment: Windows, Python 3.14, Docker Desktop Engine 29.8.2, n8n 2.50.6, Odoo Community 19.0, PostgreSQL 16. Synthetic data and generated, short-lived test credentials only.

## Failures found and resolved

1. Docker's default address pools were exhausted by existing projects. The rehearsal now inspects allocated Docker subnets and selects an unused /28 from its documented dedicated range. No existing network was removed.
2. The exported webhook did not have a `webhookId`. n8n could report a published/active workflow while not registering this entry point. The generated demonstration adds an identifier and waits for the unauthenticated endpoint to return HTTP 403 before declaring readiness. An interim direct-publication configuration did not resolve the missing identifier and was removed; the final script uses n8n's default publication mode.
3. Initial checks failed while the endpoint was unavailable. Those failed attempts are not counted as passing evidence.

## Scope of passing evidence

The seven HTTP integration checks and separate browser create/replay are recorded in the adjacent JSON files. Persistence was checked using an independent Odoo JSON-2 read. No test of the live ChatGPT Sites or cloud n8n instance was performed. No customer contact, model inference, approval decision or outbound delivery occurred.

After correcting setup, the final script was run from an empty database and all seven HTTP checks passed again. `verification.json` is that clean-start run; `browser-verification.json` is the earlier separate browser run. The Odoo image identified itself as 19.0-20261215. Image digests are retained in the automated report. Disposable resources were removed after verification.

The n8n image reports a missing Python task runner and internal-runner deprecation notices. This workflow does not use Code/Python nodes; this rehearsal does not validate a production task-runner deployment.

At the first milestone, sequential search/create/update was demonstrated; concurrency, uncertain-delivery recovery and production acceptance remained open. The bounded gateway extension below addresses part of that remaining work.

## Subsequent gateway durability milestone

The gateway extension passed eight controlled regression tests, seven baseline HTTP checks and seven delivery/recovery scenarios locally. Eight simultaneous same-key requests produced one CRM record and one ledger delivery attempt. A controlled timeout after a real CRM write held both the original key and a new key for that email; an independent marker read reconciled persistence without another delivery. A deliberately injected timeout before sending left an empty CRM read unresolved. A separate process reopened a completed request and returned the cached result without invoking transport.

Browser submission, repeat submission and page reload retained one request ID. The independent CRM read found one marked record and the ledger recorded one attempt. See `delivery-browser-verification.json` and `browser-durable-replay.jpg`. These are separate from the earlier browser captures.

The new gateway ledger addresses concurrency and uncertain outcomes within its single-host scope. The original direct n8n webhook is unchanged and bypasses that protection. Processing claims left by a crashed worker remain held; no automatic expiry or forced retry is implemented. All disposable services and the local ledger were removed after verification.
