# Durable enquiry delivery and recovery

This extends the isolated website-to-n8n-to-Odoo rehearsal. It coordinates delivery at the local Python gateway using SQLite transactions. It is not a distributed transaction or a production release.

## Request contract

Every valid `/api/enquiry` submission requires an `Idempotency-Key` header containing a canonical UUID. The browser creates one and retains it for the same payload in session storage. Submitting unchanged fields reuses the key; editing the enquiry creates a new key. A caller must retain the key when the response is uncertain.

The gateway normalizes the email, stores a payload fingerprint, and commits a processing claim before contacting n8n. A unique request key prevents duplicate claims across threads and processes using the same database. A partial unique index holds the same normalized email while a request is processing or unknown. A different key cannot bypass an uncertain request for that email.

| Observed state | Result | Remote submission |
| --- | --- | --- |
| New key, no email hold | Claim committed, then contact n8n | One attempt |
| Completed key, same payload | Cached response, `replayed: true`, and the original CRM ID when present | None |
| Same key, changed payload | HTTP 409 conflict | None |
| Processing key or held email | HTTP 409, inspect state | None |
| Unknown delivery | HTTP 502 initially; subsequent attempts are held | No automatic resend |
| Unknown with unique matching CRM marker | Reconciled persistence, then cached result | None |

Gateway records live in `.local-web-crm/requests.sqlite`, alongside disposable configuration. They contain synthetic email addresses and payload hashes, not integration keys. The database is ignored by Git and removed by `down`. Request IDs are identifiers, not authentication credentials. Do not expose this guest test server publicly.

## Inspect and recover

Read a request's local state at `GET http://127.0.0.1:18779/api/requests/REQUEST_UUID`. The endpoint returns the state and ID, not the email or configuration.

Each CRM description includes `[rehearsal-request:REQUEST_UUID]`. For an **unknown** outcome, run:

```text
python scripts/website_crm_demo.py reconcile --request-id REQUEST_UUID
```

The command independently queries Odoo for the recorded email. It confirms persistence only when exactly one record includes this request's marker. It does not send a new enquiry. No record, the wrong marker or multiple records leave the hold in place: absence does not prove that a delayed write cannot still complete.

A process crash after claiming can leave a request **processing**. It stays blocked after restart. This rehearsal does not automatically expire that claim or infer that a crashed worker had no effect. Investigate the stopped worker and upstream execution before designing an authorized resolution. Do not delete the ledger or invent a new key to force a resend.

## Reproduce checks

With the disposable services and form running:

```text
python -m unittest discover -s scripts -p test_enquiry_delivery.py -v
python scripts/website_crm_demo.py verify
python scripts/rehearse_request_delivery.py
```

The eight regression tests use controlled transports, including a counted concurrent sender and a separate process that exits after claiming. They are not provider-delivery evidence.

The delivery rehearsal uses the actual n8n webhook and Odoo CRM for concurrent submissions and persistence checks. It explicitly injects a timeout **after a successful real CRM write** to test unknown-outcome handling, then independently checks the CRM marker. A second injected failure occurs **before sending**; an empty CRM read must not release that hold. These are controlled faults, not observed provider outages.

The report is written only after every check passes. The baseline and durability reports remove their old output before verification, so a failed run cannot leave an old report looking current.

## Limits and next acceptance

- Coordination requires all gateway workers to share one SQLite database on a single host. No multi-region or separate-database guarantee is made.
- Calling n8n directly bypasses this ledger. The original native search/create workflow alone still has a concurrency race.
- Remote CRM writes and local result recording are not atomic. The design stops and seeks evidence when their outcomes diverge; it does not promise exactly-once delivery.
- A retained marker confirms CRM persistence, not AI correctness, approval or customer-message delivery.
- Production identity, retention, rate limits, monitoring, backups and operational ownership need separate design and acceptance.
- Live Site connection, real approval and outbound delivery remain unverified.

Use the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md) for the next connected phase. It separates existing local evidence from the still-required staging targets, request-bound approval implementation and actual test delivery receipts.

A new success receipt requires a positive integer `crm_record_id`. A success response missing that identifier leaves the request unknown and held for independent CRM-marker reconciliation. Completed ledger entries saved before this contract still replay their original result without sending a new write. Independently verify their CRM record before using it for approval or delivery.
