# Local request-bound approval contract

Company hosting access is not required for this milestone. The WordPress connection remains pending; no cPanel access, site change or customer message is involved.

`scripts/enquiry_approval.py` provides a SQLite-backed local contract. It saves an immutable snapshot of the request UUID, CRM record, draft version and text, channel and recipient alias. It binds a pending decision to one assigned reviewer identifier and an expiry.

- Only an actual boolean decision is accepted, from the assigned identity supplied by a trusted backend.
- A rejected or already-decided record cannot be rewritten.
- A claim requires an approved, unexpired record and an exact snapshot fingerprint match.
- The claim transaction changes the record to `claimed` and returns a unique claim ID before any downstream work.
- Concurrent claim attempts against the same database yield one successful claim per approval record. Reopening that database does not make it reusable.
- Creation, decision and claim events retain actor identifiers and timestamps.

## Reproduce

```text
python -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
```

Eight approval regression tests passed locally alongside the existing seventeen enquiry tests. They cover missing/pending approval, rejection, wrong reviewer, text instead of a boolean, exact expiry, all six snapshot fields changing, concurrent consumption, database reopening and audit records. All identities, drafts and recipients are synthetic fixtures.

## Integration boundaries

This module has no HTTP endpoint and is not wired into the live n8n export, Slack or any outbound provider. Caller authentication, reviewer-role authorization and a trusted server clock must be supplied by a future backend. An untrusted client must never choose the reviewer identity or time arguments. The stored reviewer identifier alone is not proof of a logged-in human or independent review.

The guarantee is one claim **per approval record**, not a global send guarantee across separately created approvals. A future outbound coordinator must enforce its own unique delivery key across approval records and bind the returned claim to that attempt. No provider delivery, acknowledgement or receipt is simulated as real here.

A crash after claim remains consumed. Reconciliation and an explicit recovery procedure are needed before any further provider attempt; no automatic reset is implemented. Workers must share one SQLite database on a single host. This is neither a distributed transaction nor a production deployment.

Before actual message testing, integrate the contract with authenticated reviewers, the approved-recipient allowlist, a durable outbound-attempt ledger and provider receipt reconciliation. Then run an actual independent human decision and approved test-recipient acceptance separately.
