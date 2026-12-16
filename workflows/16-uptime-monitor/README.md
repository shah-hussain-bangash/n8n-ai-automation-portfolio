# Website Uptime Monitor

Callable monitor checks a supplied domain with an HTTP timeout, classifies response status and logs downtime alerts to Google Sheets.

**Status:** Inactive export. Three loopback scenarios passed with simulated Google Sheets. The parent fixture confirmed that Up and Down statuses are returned after the alert branch. [Execution evidence](../../docs/evidence/2026-12-15/master-traffic-orchestrator.json).

## Architecture

Entry points: `Execute Workflow Trigger`

Integrations: HTTP website checks, Google Sheets, Parent n8n workflow.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- Requires a caller supplying Website_ID and Domain. It has no independent schedule.
- Test DNS, TLS, timeout and network exceptions; neverError handles HTTP status responses but does not establish recovery from every transport failure.
- Classify Status sets ok=true even when the site is Down. The parent must distinguish collector execution status from website availability.
- The return node emits the classifier result for both healthy and down sites. A missing domain uses the existing Unknown result.

## Validation

8 nodes and 8 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Local fixtures checked Up, Down, and Unknown. One downtime alert reached the simulated Sheets destination.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Execute Workflow Trigger | `n8n-nodes-base.executeWorkflowTrigger` | default |
| Has Domain? | `n8n-nodes-base.if` | default |
| Check Website | `n8n-nodes-base.httpRequest` | default |
| Classify Status | `n8n-nodes-base.code` | default |
| Is Down? | `n8n-nodes-base.if` | default |
| Log Downtime Alert | `n8n-nodes-base.googleSheets` | append |
| Return Uptime Status | `n8n-nodes-base.code` | default |
| Status Skipped | `n8n-nodes-base.set` | default |

## Source

Prepared from the owner-supplied export `WF-06 Uptime Monitor.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No production performance metrics or screenshots are claimed.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Subworkflow call with site URL |
| Control | Scheduled parent |
| Expected output | Availability state and alert row |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Pass a website ID and an authorized test domain through the parent. Compare Up, Down and Unknown results, and check the alert destination for a simulated Down case.
3. Try an empty domain and a failing HTTP status. Test transport failures separately. Interpret collector execution success separately from availability.

### Evidence and reproduction

- Run the standalone uptime and shared collector rehearsals. The loopback test used a simulated sheet sink. [Shared traffic suite](../../docs/evidence/2026-12-15/traffic-suite-integration.json).
- Run these isolated rehearsals from the repository root with Python 3 and n8n 2.50.6 on `PATH`.

  ```bash
  python3 scripts/rehearse_uptime.py
  python3 scripts/rehearse_collectors.py
  ```
