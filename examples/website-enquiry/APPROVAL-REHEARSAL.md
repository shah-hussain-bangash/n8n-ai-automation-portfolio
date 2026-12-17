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

The rehearsal accepts test recipient aliases only. A local allowlist checks reviewer fixture identities. Mailpit mode verifies local SMTP capture for a fixed synthetic email address. Authenticated reviewer access and delivery through an external provider remain staging checks.

## Reproduce

From the repository root, run the local regression tests:

```bash
python3 -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
```

With the [disposable n8n and Odoo services running](README.md), run:

```bash
python3 scripts/rehearse_enquiry_approval.py
```

To verify the email at the SMTP boundary, start a fresh disposable Mailpit inbox with Docker:

```bash
docker run --detach --rm --name approval-mailpit \
  -p 127.0.0.1:18125:1025 -p 127.0.0.1:18825:8025 axllent/mailpit:v1.27.4
curl --fail --retry 15 --retry-all-errors --retry-delay 1 --max-time 3 \
  http://127.0.0.1:18825/api/v1/messages
python3 scripts/rehearse_enquiry_approval.py --mailpit
docker rm -f approval-mailpit
```

GitHub Actions uses this SMTP mode. The rehearsal checks the inbox is empty after blocked attempts and reads back exactly one captured message after the approved attempt and a blocked replay. It compares the message ID, recipient, subject and body over the Mailpit API. Both endpoints bind to loopback. The email uses `example.invalid` addresses and the container has no relay configured. Start a fresh inbox for each run.

The default in-process rehearsal independently reads the test record in Odoo, stages a synthetic message for that exact ID and then calls an in-process fixture transport once. It verifies that attempts before approval, after changing the text and after replay are blocked. The CI artifact contains the result and draft fingerprint.

In the same hosted run, a second synthetic enquiry exercises a lost acknowledgement. The transport sends one message over SMTP, confirms SMTP acceptance, and then deliberately raises a timeout before the ledger can record the reference. After the ledger reopens, the draft remains `unknown`, a replay is blocked, and a separate inbox read finds exactly one message for that draft. The rehearsal leaves the hold in place. [Archived result](../../docs/evidence/2026-12-16/website-crm-and-approval.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49803495208)

A claimed or unknown attempt stays held. The rehearsal does not retry automatically or release it on expiry. Before adapting this for staging, connect a trusted reviewer identity, configure test recipients on the server, and verify the provider receipt and reconciliation process in the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md).
