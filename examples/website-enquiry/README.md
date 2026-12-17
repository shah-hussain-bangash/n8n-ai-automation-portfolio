# Website enquiry to native Odoo CRM

A local integration rehearsal that extends workflow 01 with a real browser form and a published n8n webhook. The CRM nodes are copied from the exported workflow, not replaced with simulated HTTP services. Production exports and live websites are unchanged.

```mermaid
flowchart LR
    Browser[Local synthetic enquiry form] --> Gateway[Loopback Python gateway]
    Gateway -->|server-held webhook key| Webhook[n8n production webhook]
    Gateway --> Ledger[(Durable SQLite request ledger)]
    Webhook --> Validate[Required-field check]
    Validate --> Search[Native Odoo lead search]
    Search --> New[Native create]
    Search --> Existing[Native update]
    New --> Reply[HTTP response]
    Existing --> Reply
    Check[Independent verification] -->|JSON-2 search_read| Odoo[(Disposable Odoo CRM)]
    New --> Odoo
    Existing --> Odoo
```

[Approval and recovery case study](CASE-STUDY.md) · [Approval rehearsal](APPROVAL-REHEARSAL.md) · [Staging acceptance](../../docs/STAGING-ACCEPTANCE.md)

## Run locally

Requirements: Python 3.11+, Docker Compose, free loopback ports 18769/18778/18779. First initialization downloads Odoo 19.0, n8n 2.50.6 and PostgreSQL 16 images and may take several minutes. Docker must be available. The script allocates an unused /28 within 10.245.232.0/24; check local routing suitability if your environment uses that range.

From the repository root:

```text
python scripts/website_crm_demo.py prepare
python scripts/website_crm_demo.py serve
```

Open http://127.0.0.1:18779/. Submit only invented names and an `@example.invalid` email. Submit again with the same email and a changed message to exercise sequential update. A new success response carries the Odoo `crm_record_id` returned by the native create or update node. The verification command checks it against an independent CRM read. An unchanged replay reuses the same ID from the ledger.

In another terminal:

```text
python scripts/website_crm_demo.py verify
python scripts/rehearse_request_delivery.py
```

The seven automated checks cover missing email in the actual n8n webhook, rejection of a non-synthetic email, an untrusted origin and an invalid body type at the gateway, CRM create, sequential replay with the same record ID, and rejection of a missing webhook key. Results are written to `verification.json`; a failed check must not be reported as passed. Running verification creates synthetic CRM records in this disposable database.

The gateway requires a UUID `Idempotency-Key`; the browser supplies it automatically. Repeated unchanged submissions reuse the key and return a cached response. Changed content gets a new key; reusing an old key with different content returns HTTP 409. The [delivery rehearsal](delivery-verification.json) adds seven concurrency, process-reopen and controlled-loss scenarios. [Read the recovery contract](DELIVERY-RECOVERY.md) before retrying any unconfirmed request.

Stop the form server with Ctrl+C, then remove this rehearsal's containers, dedicated network, volumes and local credentials:

```text
python scripts/website_crm_demo.py down
```

Only resources belonging to the generated `portfolio-web-crm-*` project are removed. Existing services and databases are not used. If preparation fails, run `down` before retrying. Do not commit `.local-web-crm/`; it holds generated disposable credentials. On a shared Windows machine restrict access to the checkout: Python's file mode does not establish a Windows ACL.

## What the evidence means

The 16 December 2026 local run passed all seven HTTP checks. [Browser evidence](browser-verification.json) records a separate create and replay, followed by an independent CRM read. [Created](browser-created.jpg) and [updated](browser-updated.jpg) are actual browser captures. Browser and automated cases use different synthetic records and must not be presented as one execution.

[workflow.json](workflow.json) is the generated, inactive CRM-only workflow for review. The script regenerates it from the original export during setup, adding a webhook identifier required by n8n registration, header authentication and explicit HTTP responses. The original export is unchanged. A clean database startup is verified separately; initial failures and their corrections are recorded in [RUN-NOTES.md](RUN-NOTES.md).

- Actual HTTP ingress, n8n execution and Odoo CRM persistence can be verified locally.
- The server permits synthetic email addresses only; its credential never enters the HTML.
- The local gateway ledger coordinates repeated requests and holds unresolved email identities. This depends on a single shared SQLite database; the original direct-webhook search/create path still has a race under simultaneous requests.
- An ambiguous timeout is held without automatic resend. Independent reconciliation requires exactly one CRM record bearing that request's marker. A processing claim left by a crashed process remains held for investigation.
- This form is a local test entry point, not a deployed ChatGPT Site or production enquiry service.
- The intake run covers local CRM persistence. A separate [approval and Mailpit recovery rehearsal](CASE-STUDY.md) verifies synthetic review and controlled delivery. Live cloud credentials, external messages, customer adoption and business impact remain outside both rehearsals.

## Reproduce the n8n Cloud intake dry run

Use an empty workflow in a test n8n workspace.

1. Open the [workflow canvas JSON](n8n-cloud-intake-dry-run.json) and copy the complete raw JSON.
2. Click an empty area of the new workflow canvas and paste the JSON. Confirm the canvas contains **Manual test only** and the detached Odoo nodes show **Deactivated**.
3. Choose **Execute workflow** in the editor. Inspect **Valid synthetic enquiry** and **Rejected by fixture guard** in the execution logs.
4. Verify one accepted item named `valid` and two rejected items named `missing_email` and `non_fixture_domain`.

The canvas copy contains the three synthetic inputs and the recorded branch logic. Manual execution reaches only validation and result nodes. The reproduction uses no Odoo account, public webhook, or messaging provider. [Saved cloud run and screenshots](../../docs/evidence/2026-12-16/n8n-cloud-intake-dry-run.md)

## Before a live pilot

The [six-field Elementor JSON bridge](ELEMENTOR-BRIDGE.md) extends the local gateway for the selected WordPress form. It retains phone, exact AED budget and Arabic area preference, with a separate native-CRM verification report. It is not installed on WordPress or connected to the public site.

Choose an authorized site and staging CRM, define retention and consent, validate request coordination for the intended deployment topology, add rate limiting and abuse controls, document ownership and recovery, and verify approval and outbound delivery separately with approved test recipients. Keep every production claim tied to its own observed evidence.

## Draft approval rehearsal

The [approval rehearsal](APPROVAL-REHEARSAL.md) binds an exact synthetic draft and recipient alias to a confirmed Odoo record. A synthetic reviewer authenticates on loopback. The [case study](CASE-STUDY.md#evidence-by-capability) links the separate preview, console review, lost receipt, interrupted sender, and operator recovery runs.
