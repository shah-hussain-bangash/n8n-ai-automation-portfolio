# Draft-bound approval rehearsal

This local rehearsal uses the same SQLite ledger as the website enquiry gateway. It stages a draft only after the recorded request has a positive Odoo record ID. The stored fingerprint covers the request, record, draft version, expiry, exact subject and body, channel and recipient alias.

| Decision or outcome | Local behavior |
| --- | --- |
| Missing or incorrect reviewer credential | Refuse preview and review with HTTP 401 |
| Authenticated preview of a current pending draft | Return the exact draft and fingerprint without changing its state |
| Unknown draft or draft already decided, expired or superseded | Return no draft content |
| Reviewer identity supplied in the request body | Refuse the request with HTTP 400 |
| Mismatched fingerprint or replayed decision | Refuse the decision with HTTP 409 |
| Rejected, expired or superseded draft | Refuse delivery |
| Edited text, channel or recipient | Require a fresh draft and decision |
| Concurrent delivery attempts | Claim the approved draft once, before calling the transport |
| Transport receipt present | Record accepted and retain the reference |
| Timeout or missing receipt | Hold as unknown without resending |
| One exact Mailpit capture for a claimed or unknown attempt | Record local acceptance from the observed message ID |
| Missing, wrong or duplicate capture | Keep the attempt unknown |

The review endpoint binds to loopback and starts with a fresh bearer credential for one allowlisted reviewer fixture. The server derives the recorded reviewer identity from that credential. The reviewer reads `GET /draft/<draft-id>` first. It returns the request ID, Odoo record ID, subject, exact body, channel, recipient alias, expiry and fingerprint. The response excludes the reviewer identity and transport receipt and uses `Cache-Control: no-store`. The decision request body contains only the draft ID, its fingerprint and the decision. The credential stays in memory and is excluded from logs and artifacts. Mailpit mode verifies local SMTP capture for a fixed synthetic email address.

## Recorded rehearsal

The [verified Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49774195963) passed 29 local checks and the disposable service journey. n8n returned the same Odoo record ID that a separate CRM read found. The loopback endpoint rejected missing and incorrect credentials, a forged reviewer field, a changed fingerprint and a repeated decision. One message reached Mailpit for the approved draft. The rehearsal verified the captured recipient, subject and body and read the accepted state after reopening the ledger. [Archived JSON result](authenticated-reviewer-native.json)

The reviewer and recipient were synthetic. Production identity, deployed staging and external provider delivery remain to be verified.

## Authenticated preview evidence

The [connected rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49779865017) ran 31 local checks before the disposable n8n, Odoo and Mailpit journey. The authenticated preview returned the same pending draft that was staged for the independently verified Odoo record. Reading it left the state pending. The rehearsal submitted the preview's fingerprint, verified that a decided draft could no longer be previewed, and observed exactly one captured email after approval. The [archived result](authenticated-draft-preview-native.json) records these checks without the reviewer credential or message text.

## Interactive review evidence

The [connected rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49789492624) passed 34 local tests and used the same console code with controlled input. It independently verified the Odoo record, cancelled one review without changing the pending state, and displayed the exact stored draft before submitting its fingerprint for approval. The approved draft produced one matching Mailpit capture. The [archived JSON](interactive-review-native.json) records the outcome. The tests also cover rejection and supersession during preview.

## Reproduce

From the repository root, run the local regression tests:

```bash
python3 -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
```

With the [disposable n8n and Odoo services running](README.md), run:

```bash
python3 scripts/rehearse_enquiry_approval.py
```

To step through a review yourself, add `--interactive`:

```bash
python3 scripts/rehearse_enquiry_approval.py --interactive
```

The terminal shows the synthetic request and Odoo IDs, recipient alias, channel, expiry, exact subject and body, and fingerprint before accepting a decision. Arabic text remains readable, and control characters are shown as escapes. Type `approve` or `reject`, or press Enter to cancel. Cancellation leaves the draft pending. Rejection records a denial. Both stop the rehearsal before any email is sent. Approval submits the fingerprint from the displayed preview and continues to the fixture transport.

To verify the email at the SMTP boundary, start a fresh disposable Mailpit inbox with Docker:

```bash
docker run --detach --rm --name approval-mailpit \
  -p 127.0.0.1:18125:1025 -p 127.0.0.1:18825:8025 axllent/mailpit:v1.27.4
curl --fail --retry 15 --retry-all-errors --retry-delay 1 --max-time 3 \
  http://127.0.0.1:18825/api/v1/messages
python3 scripts/rehearse_enquiry_approval.py --mailpit
docker rm -f approval-mailpit
```

GitHub Actions uses this SMTP mode. The rehearsal checks the inbox is empty after blocked attempts and reads back exactly one captured message after the approved attempt and a blocked replay. It compares the message ID, recipient, subject and body over the Mailpit API. Both endpoints bind to loopback. The email uses `example.invalid` addresses and the container has no relay configured. Start a fresh inbox for each run. The same run stages two further synthetic enquiries for the lost-receipt and interrupted-sender tests below.

The rehearsal independently reads the test record in Odoo, stages a synthetic message for that exact record ID, and exercises authenticated preview and approval over HTTP. It checks the preview against the stored draft and submits the returned fingerprint for approval. It checks for missing and incorrect credentials, a forged reviewer field, a changed fingerprint and a replayed decision. After approval, it checks that edited delivery and replay are blocked. The CI artifact records the draft fingerprint, CRM ID, reviewer checks and delivery outcome.

## Lost SMTP receipt

The [earlier hosted baseline](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49803495208) verified that a lost acknowledgement held the draft and blocked a resend. The baseline left the hold in place. [Archived result](../../docs/evidence/2026-12-16/website-crm-and-approval.json)

The second Mailpit scenario records a fresh Odoo receipt, approves an exact draft, and sends it once to the disposable inbox. The rehearsal then simulates losing the local SMTP receipt before it is saved. The ledger records `unknown`, and replay of the approval cannot send again.

Reconciliation reads the complete disposable inbox and requires one capture with the draft's deterministic Message-ID, exact sender, recipient, subject, and plain-text body. It records that observed ID in the existing approval ledger, without calling the sender. Missing, partial, conflicting or duplicate evidence leaves the hold in place. The rehearsal compares inbox counts before and after reconciliation and reopens SQLite to verify the accepted state.

The [connected GitHub rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49792580526) passed 36 local checks. The held draft had one send attempt, and the disposable inbox contained two messages before and after reconciliation: one from the earlier approval scenario and one from the lost-receipt scenario. SQLite retained the reconciled acceptance after reopening. [Archived evidence](lost-smtp-receipt-native.json)

## Sender process interrupted after capture

The third scenario starts a separate worker. It claims the approved draft, submits it to Mailpit and exits before saving a transport result. The parent reopens SQLite and confirms that the claim is still durable. Reconciliation leaves it held until the mailbox yields one exact capture. The parent checks that the inbox count does not increase during recovery and that another delivery attempt is blocked.

The [connected GitHub rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49795730019) passed 38 local checks and verified this path against the disposable services. The interrupted worker left a durable claim, empty evidence left it held, and one matching capture resolved it. The inbox contained three messages before and after reconciliation, including one in the interrupted scenario. The [archived result](interrupted-sender-native.json) records the held and final states.

### Reconcile from the terminal

With the same disposable n8n, Odoo and Mailpit services running and an empty Mailpit inbox, leave the interrupted-sender scenario on hold:

```bash
python3 scripts/rehearse_enquiry_approval.py --mailpit --hold-interrupted
python3 scripts/reconcile_rehearsal_delivery.py list
```

Copy the held draft ID from the list or rehearsal output. Run the read-only check before applying the result:

```bash
python3 scripts/reconcile_rehearsal_delivery.py inspect YOUR_DRAFT_ID
python3 scripts/reconcile_rehearsal_delivery.py apply YOUR_DRAFT_ID
```

Both commands check the current Mailpit inbox. Inspection leaves the ledger unchanged. Apply records acceptance only when one exact capture matches. Neither command sends mail or prints the draft body. Without a match, the delivery stays held.

The [connected GitHub rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49800862137) passed 41 local checks and exercised all three commands against both the lost receipt and the interrupted sender. In each case, list showed the held draft, inspect left its state unchanged, and apply recorded the exact capture. The inbox count stayed unchanged during each reconciliation. [Archived command results](operator-reconciliation-native.json)

If a sender reports a late outcome after the matching capture was reconciled, the observed acceptance is retained. A conflicting late receipt is rejected. The reconciliation covers the disposable Mailpit fixture. Staging still requires provider-specific evidence, a trusted identity provider and an authorized test recipient. See the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md).
