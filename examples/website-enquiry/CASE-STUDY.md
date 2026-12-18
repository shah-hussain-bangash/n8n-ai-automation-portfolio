# Website enquiry, approval and delivery recovery

This real estate automation rehearsal sends a synthetic property enquiry from a local form through n8n to native Odoo CRM. A separate approval path lets a reviewer inspect the exact draft, approve it, and check that a Mailpit capture can resolve a lost delivery result without a second send.

[Set up the demo](README.md#run-locally) · [Run the approval and recovery checks](APPROVAL-REHEARSAL.md#reproduce) · [View the latest connected run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49800862137)

## Follow a lead through the workflow

1. **Submit the enquiry.** The [local form rehearsal](README.md) exercises a published n8n webhook in the disposable instance. Odoo creates the lead and a sequential replay updates the same CRM record. A separate read verifies the returned record ID.
2. **Check the draft.** An authenticated loopback reviewer previews the pending subject, body, channel, recipient alias, expiry, and fingerprint. The preview leaves the draft pending. Approval binds to that exact draft and the verified CRM record.
3. **Send to the test inbox.** The transport claims the approved draft in SQLite before submitting it to Mailpit. The rehearsal checks the captured sender, recipient, subject and body.
4. **Recover a held delivery.** A lost receipt leaves the draft `unknown`. An interrupted worker can leave it `claimed`. Inspect the inbox without changing the ledger. Apply acceptance only after one exact capture matches.

```mermaid
flowchart TD
  Draft["Authenticated draft preview"] --> Approval{"Exact draft approved?"}
  Approval -->|Yes| Claim["Commit delivery claim"]
  Approval -->|No| Stop["Leave unsent"]
  Claim --> Inbox["Submit to disposable Mailpit inbox"]
  Inbox --> Receipt{"Receipt recorded?"}
  Receipt -->|Yes| Accepted["Record acceptance"]
  Receipt -->|No| Held["Keep delivery on hold"]
  Held --> Match{"One exact capture?"}
  Match -->|Yes| Accepted
  Match -->|No| Held
```

## Evidence by capability

These are separate synthetic runs. The latest run exercised both recovery paths and passed **41 local tests** before native n8n, Odoo and Mailpit verification.

| Capability | Observed result | Evidence |
| --- | --- | --- |
| Reviewer authentication | Missing or wrong credentials, a forged reviewer field, a mismatched fingerprint and a replayed decision were rejected. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49774195963) · [JSON](authenticated-reviewer-native.json) |
| Exact draft preview | An authenticated preview returned the pending draft and left its state unchanged. The decision used the returned fingerprint. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49779865017) · [JSON](authenticated-draft-preview-native.json) |
| Interactive reviewer | Cancelling left the draft pending. Approving the displayed version yielded one matching Mailpit capture. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49789492624) · [JSON](interactive-review-native.json) |
| Lost SMTP receipt | The attempt stayed `unknown` until mailbox evidence confirmed acceptance. The held draft had one send attempt. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49792580526) · [JSON](lost-smtp-receipt-native.json) |
| Sender interrupted after capture | Reopening SQLite found a durable `claimed` state. A matching capture resolved it without a resend. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49795730019) · [JSON](interrupted-sender-native.json) |
| Operator recovery | List found both holds. Inspect left them unchanged. Apply recorded acceptance, and each held draft still had one capture. | [Run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49800862137) · [JSON](operator-reconciliation-native.json) |

In the latest run, the inbox stayed at **two messages** during lost-receipt recovery and **three messages** during interrupted-sender recovery. Those totals include the earlier scenarios. Each held draft had exactly one matching capture.

## n8n Cloud intake evidence

A separate unpublished draft ran the intake check in n8n Cloud. One synthetic enquiry reached the accepted branch and two reached the rejected branch. Its CRM nodes were detached and deactivated. [Execution screenshots](../../docs/evidence/2026-12-16/n8n-cloud-intake-dry-run.md) · [Reproduce the same intake checks](README.md#reproduce-the-n8n-cloud-intake-dry-run)

## Reproduce the evidence

1. Start the disposable gateway, n8n and Odoo using the [local setup](README.md#run-locally). Run the CRM verifier to confirm the native record ID.
2. Follow the [Mailpit and approval instructions](APPROVAL-REHEARSAL.md#reproduce) with a fresh inbox. The published CI definition runs the same integration path. [CI workflow](../../.github/workflows/website-crm.yml)
3. For a manual recovery demo, leave the interrupted draft on hold and run the [terminal walkthrough](APPROVAL-REHEARSAL.md#reconcile-from-the-terminal). Compare `state_before`, `state_after` and the mailbox capture count with the [latest report](operator-reconciliation-native.json).

Production identity, a live WordPress connection, and external email or WhatsApp delivery remain open. The [Elementor bridge](ELEMENTOR-BRIDGE.md) verifies the six-field mapping locally. AI classification belongs to the [separate lead workflow](../../workflows/01-ai-real-estate-lead-management/README.md). Use the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md) for connected verification.
