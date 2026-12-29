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

## Supplemental monitoring watchdog reference (29 December 2026)

[27/27 isolated SQLite reference cases](../../docs/evidence/2026-12-29/monitoring-watchdog-reference.json) · [Reference implementation](../../examples/monitoring-completion-gate/watchdog-reference/README.md). This is a separate fixture-only follow-up to the observed disconnected trigger in another monitoring workflow, not evidence that Project 16 or the separate production graph was repaired. It tests missing terminal checks, gap versus incident decisions and recovery events. No connected site probes or alert delivery were performed.
