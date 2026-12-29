# Transactional publisher safety reference

This synthetic-only Python/SQLite reference supplements Project 10. It is not wired into n8n, Telegram or LinkedIn, and does not send any requests. The existing inactive workflow export is unchanged.

```mermaid
flowchart LR
  A["Exact approved intent"] --> B["Atomic reservation"]
  B --> C["Single dispatch claim"]
  C --> D["Acknowledged"]
  C --> E["Unknown outcome"]
  D --> F["Independent receipt readback"]
  E --> F
  F --> G["Verified"]
```

## Safety boundary

- An approval is bound to a SHA-256 digest of the exact topic ID, destination, text and media fingerprint. Boolean approval and an unexpired timestamp are required at reservation and claim.
- A SQLite unique constraint protects the destination/topic pair, identical text/media within the same destination, and one-time approval IDs. A conditional update allows a single dispatch claim. A changed draft, destination or media needs its own approval.
- The state persists across reopening the local database. Failed or unknown outcomes remain blocked from automatic redispatch, including a process crash after claim.
- A receipt acknowledgement is not delivery. Verification requires an exact matching simulated independent readback, visible status and receipt identity. Mismatches are held. A synthetic receipt is unique across this reference ledger.
- The prototype does not authenticate the supplied approval or readback, check actual image bytes at dispatch, detect semantic/near-duplicate content, or perform an external side effect. A real integration needs trusted approval and provider-specific readback, atomic shared storage accessible to all workers, access controls, monitoring and a reconciliation/SLA policy. Exactly-once remote publication is not guaranteed; there is no automatic resend.

## Reproduce

Run `python3 test_publisher_ledger.py` from this directory (standard library, Python 3.12 tested). Every case creates a disposable SQLite database. The suite tests real concurrent local transactions and simulated provider receipt states. All identifiers and content are fictional. No provider credentials, production schedules, API requests or customer data.

This is a reference implementation to evaluate before authorizing integration into the production publisher. The current n8n example still requires serialization and connected rehearsal.

## Verified evidence — 29 December 2026

[Permanent report](../../../docs/evidence/2026-12-29/publisher-safety-reference.json) · [Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52517658202). All 21 local and hosted cases passed with matching implementation fingerprints and case results. Two competing reservation attempts and two competing claims each produced exactly one accepted operation. Reopening an uncertain or in-flight record held redispatch; an independently supplied matching fictional readback could reconcile the record. No external delivery was attempted.
