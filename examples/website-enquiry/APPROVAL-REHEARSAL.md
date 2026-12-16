# Draft-bound approval rehearsal

This local rehearsal uses the same SQLite ledger as the website enquiry gateway. It stages a draft only after the recorded request has a positive Odoo record ID. The stored fingerprint covers the request, record, draft version, expiry, exact subject and body, channel and recipient alias.

| Decision or outcome | Local behavior |
| --- | --- |
| Unauthorized reviewer or mismatched fingerprint | Refuse the decision |
| Rejected, expired or superseded draft | Refuse delivery |
| Edited text, channel or recipient | Require a fresh draft and decision |
| Concurrent delivery attempts | Claim the approved draft once, before calling the transport |
| Transport receipt present | Record accepted and retain the reference |
| Timeout or missing receipt | Hold as unknown for reconciliation |

The rehearsal accepts test recipient aliases only. Reviewers are fixture identities checked against a local allowlist. The code does not authenticate an actual Slack reviewer, resolve an alias to a real contact, or connect to a messaging provider. An accepted fixture receipt records a simulated provider acknowledgment. It does not prove delivery.

## Reproduce

From the repository root, run the local regression tests:

```bash
python3 -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
```

With the [disposable n8n and Odoo services running](README.md), run:

```bash
python3 scripts/rehearse_enquiry_approval.py
```

The connected-to-CRM rehearsal independently reads the test record in Odoo, stages a synthetic message for that exact ID and then calls an in-process fixture transport once. It verifies that attempts before approval, after changing the text and after replay are blocked. The CI artifact contains the result and draft fingerprint.

A claimed or unknown attempt stays held. The rehearsal does not retry automatically or release it on expiry. Before adapting this for staging, connect a trusted reviewer identity, configure test recipients on the server, and verify the provider receipt and reconciliation process in the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md).
