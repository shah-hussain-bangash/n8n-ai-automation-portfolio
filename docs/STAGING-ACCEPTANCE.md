# Website enquiry staging acceptance

This plan records how to verify the website-to-n8n-to-Odoo journey in staging. The staging test has not run. The current review candidate is [PR #29](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/29).

## Starting point

| Verified environment | Result | Evidence |
| --- | --- | --- |
| Disposable n8n, Odoo and Mailpit | 48 automated enquiry tests and both hosted jobs passed on review commit `f060ecf`. The website CRM rehearsal used a fixture reviewer and a disposable inbox. | [Review verification](evidence/README.md#17-december-review-verification) |
| n8n Cloud draft | One synthetic enquiry was accepted and two were rejected. Odoo and outbound messaging were disconnected. | [Execution screenshots and workflow](evidence/2026-12-16/n8n-cloud-intake-dry-run.md) |

Use the Cloud draft as the intake reference and the [local recovery contract](../examples/website-enquiry/DELIVERY-RECOVERY.md) for idempotency and hold behavior. The local gateway needs deployment controls before it can serve as an internet-facing endpoint.

## Inputs needed before a connected test

| Input | Current state | Needed decision |
| --- | --- | --- |
| Non-production website/form URL | Not supplied | Identify one approved staging Site and the owner of its source. |
| Non-production n8n workflow | Intake-only Cloud draft verified | Identify or create a dedicated CRM-enabled staging copy for Phase A. |
| Test CRM database/workspace | Approved staging target still required | Identify the disposable or approved Odoo test database and its test integration identity. |
| Staging gateway host | Not selected | Define where the ledger persists and which workers share it. The current guarantee is single-host only. |
| Approval reviewer | Not designated | Identify an independent reviewer for the actual test decision. Automated fixtures do not count as this review. |
| Test delivery channel/recipient | Not designated | For Phase C, select one sandbox email provider and an approved test recipient alias. Configure the destination privately. |
| Operating owner | Not designated | Assign the person responsible for alerts, holds and stopping the pilot. |

Use names and service URLs to identify the environments. Provision keys through the approved host's secret configuration, not chat or a public repository. The public acceptance record uses a recipient alias and an allowlist-configured flag, not the person's address or number.

Start with Phase A once the staging form URL, gateway host, staging workflow and Odoo test database are confirmed. The independent reviewer and approved test mailbox are needed for Phases B and C.

## Phase A · Staging intake and persistence

Before making the form public, adapt the gateway for the selected host: authentication/access policy, HTTPS, request limits, durable storage, monitoring and retention. Keep the idempotency contract intact. Validate that all gateway workers use the same coordinator; do not assume separate SQLite files coordinate multiple replicas.

Import a CRM-only workflow copy and retain the synthetic-data restriction for initial acceptance. Configure test credentials without activating the original full workflow. Record the deployed application revision, imported workflow fingerprint, environment names and run time. Persist the ledger across host restarts rather than using an ephemeral deployment directory.

| Case | Required observed result |
| --- | --- |
| One synthetic enquiry from the actual staging browser form | The approved gateway and n8n execution share a request ID; independent CRM read confirms one marked record. |
| Repeat and page reload with unchanged payload | Same request ID and cached result; no additional delivery attempt. |
| Eight simultaneous requests with the same key | One claim and one CRM record; other requests are held or receive the cached result. |
| Changed payload with a reused key | HTTP 409; CRM remains unchanged. |
| Missing required fields or missing request key | Rejected before CRM delivery. |
| Controlled response loss after CRM write | Request becomes unknown; same-key and new-key submissions for that email remain held. |
| Independent marker reconciliation | Exactly one matching CRM record confirms persistence without a resend. An absent, unrelated or ambiguous record does not clear the hold. |
| Gateway process interruption after claim | Claim survives restart and remains held for investigation. Document the operator's resolution procedure; the rehearsal has no automatic lease expiry. |

Controlled fault tests must stay within the approved test environment. Label deliberate faults as injected tests. Do not count historical local/CI results as staging results.

## Phase B · Approval contract and connected verification

The staging pilot uses authenticated reviewer approval and skips Slack. The [local approval rehearsal](../examples/website-enquiry/APPROVAL-REHEARSAL.md) evaluates this contract with a fixture reviewer and a disposable SMTP inbox. Before enabling any outbound adapter, integrate and verify the contract with the real staging reviewer and approved test destination:

- Save an immutable draft version linked to the request ID and CRM record ID.
- Bind the approval to the exact draft fingerprint, channel and recipient alias, reviewer identity and expiry time.
- Editing the draft, destination or channel invalidates the prior approval.
- A rejected, expired, missing, mismatched or already-consumed approval cannot authorize a new delivery.
- Record who decided, what was reviewed and when. Keep the independent human test decision distinct from automated routing tests.
- Claim a delivery attempt atomically before contacting the outbound provider. An uncertain result must enter reconciliation, not an automatic retry loop.

Authenticated reviewer access and external provider delivery remain staging acceptance requirements. AI drafting, if enabled, needs a separately specified model, approved knowledge sources and evaluation; CRM persistence does not prove draft quality.

## Phase C · One approved test delivery

Start with one channel and an explicit test-recipient allowlist. Use a test/sandbox provider account where supported. A provider request being accepted is not proof of recipient delivery.

Run these checks with synthetic content:

1. Missing approval, rejection, expiry and a changed draft/destination each result in **zero** provider sends.
2. An independent reviewer approves one exact draft for the approved test recipient.
3. The valid decision authorizes one recorded provider attempt.
4. Replay cannot authorize a second attempt. Capture the provider message ID without exposing credentials or personal contact details.
5. Confirm delivery using the provider's authenticated receipt mechanism and the approved recipient's observed receipt. Record accepted, delivered, failed and unknown as distinct states.
6. Inject an ambiguous acknowledgement in the approved test adapter. Demonstrate reconciliation before any further attempt.

No live customer contact is part of this acceptance plan. The recipient and workflow targets must be identified before this phase can run.

## Completion record and stopping point

Copy [staging-acceptance-template.json](staging-acceptance-template.json) for an actual run. Fill observed results and link evidence only after executing each case. Keep unexecuted cases `not_run` and missing prerequisites `blocked`; never replace them with assumed passes.

Before a pilot, retain evidence for the actual deployed revision and workflow, the independent reviewer decision, CRM persistence, the approved delivery receipt and a ledger recovery exercise. Confirm the operating owner can stop new intake and hold unresolved work without deleting evidence.

The go-live decision remains pending until the owner reviews those results. This plan does not merge the PR, deploy services, change a live Site, activate a production workflow or authorize outreach.
