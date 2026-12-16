# PageSpeed Performance Monitor

Callable mobile PageSpeed Insights check extracts performance score, first contentful paint and largest contentful paint, then upserts a dated Google Sheets row.

**Status:** Sanitized workflow export for configuration and review. Inactive by default. [Fixture execution evidence](../../docs/collector-execution-2026-12-04.json) covers mapping and routing. The isolated regression test verifies that an upstream payload without a valid score returns an error status and skips the write. External provider authentication and sheet writes require a connected test.

## Architecture

Entry points: `Execute Workflow Trigger`

Integrations: Google PageSpeed Insights, Google Sheets, Parent n8n workflow.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- Requires a caller supplying Website_ID and Domain. Configure the API credential and destination spreadsheet/tab.
- The HTTP node enables neverError. Check for API errors and missing Lighthouse results before treating a run as successful.
- Review the final Status OK mapping against the parser ok flag; a completed request may still contain no score.
- Verify quotas, request timeouts and upsert matching with one test domain before scheduling a large list.

## Validation

7 nodes and 6 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Static checks do not establish expression correctness, API compatibility, delivery success or production readiness. No service was contacted and no messages or calls were sent.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Execute Workflow Trigger | `n8n-nodes-base.executeWorkflowTrigger` | default |
| Has Domain? | `n8n-nodes-base.if` | default |
| PageSpeed Insights | `n8n-nodes-base.httpRequest` | default |
| Extract Scores | `n8n-nodes-base.code` | default |
| Upsert PageSpeed | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Status OK | `n8n-nodes-base.set` | default |
| Status Skipped | `n8n-nodes-base.set` | default |

## Source

Prepared from the owner-supplied export `WF-07 PageSpeed Monitor.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No production performance metrics or screenshots are claimed.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Subworkflow call with page URL |
| Control | Scheduled parent |
| Expected output | Performance rows |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Call PageSpeed for a test page and verify that the performance score and paint timings are attributed to the correct website and date.
3. Provide a missing or invalid score. Verify the collector reports an issue and skips the performance write. Check quota or schema errors before retrying.

### Evidence and reproduction

- Run the shared collector rehearsal. Verify API access and the connected destination using one test domain. [Shared traffic suite](../../docs/evidence/2026-12-15/traffic-suite-integration.json).
- Run these isolated rehearsals from the repository root with Python 3 and n8n 2.50.6 on `PATH`.

  ```bash
  python3 scripts/rehearse_collectors.py
  ```
