# GSC Daily Collector

Callable collector accepts website metadata and a Search Console property, requests date-level search analytics for the previous three days and upserts daily Google Sheets metrics.

**Status:** Inactive export. Local fixtures verified valid rows, empty successful responses, and provider errors. [Integrated suite evidence](../../docs/evidence/2026-12-15/traffic-suite-integration.json).

## Architecture

Entry points: `Execute Workflow Trigger`

Integrations: Google Search Console API, Google Sheets, Parent n8n workflow.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- This export has an Execute Workflow Trigger, not a daily schedule. Configure a parent workflow to call it with Website_ID, Domain and GSC_Property.
- Configure the HTTP node Google API credential and grant access to the exact URL-prefix or domain property supplied by the caller.
- An empty successful response returns a zero-row success without a sheet upsert. HTTP errors and invalid payloads return a collector warning without writing rows.
- Select the spreadsheet and daily tab, create the listed columns and verify upsert matching on Website_ID and Date.
- Preserve CTR units consistently in reporting; the code stores the API CTR value directly without percentage conversion.

## Validation

9 nodes and 8 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). The fixture suite verified metric mapping and positive, empty, and error routes with simulated provider and Sheets responses.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Execute Workflow Trigger | `n8n-nodes-base.executeWorkflowTrigger` | default |
| Has GSC Property? | `n8n-nodes-base.if` | default |
| GSC Search Analytics | `n8n-nodes-base.httpRequest` | default |
| Build GSC Rows | `n8n-nodes-base.code` | default |
| Has Search Console rows? | `n8n-nodes-base.if` | default |
| GSC no data or error | `n8n-nodes-base.code` | default |
| Upsert GSC_Daily | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Status OK | `n8n-nodes-base.set` | default |
| Status Skipped | `n8n-nodes-base.set` | default |

## Source

Prepared from the owner-supplied export `WF-04 GSC Daily Collector.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No production performance metrics or screenshots are claimed.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Subworkflow call with site and date |
| Control | Scheduled parent |
| Expected output | Clicks, impressions, CTR and position |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Call with a test Search Console property and date. Compare clicks, impressions, CTR and position with the row attributed to that website.
3. Test a valid empty report and an upstream error. The parent should be able to distinguish them. Check the authorized property and date before replay.

### Evidence and reproduction

- Run the shared collector rehearsal. The integrated archive covers native subworkflow routing with simulated providers. [Shared traffic suite](../../docs/evidence/2026-12-15/traffic-suite-integration.json).
- Run these isolated rehearsals from the repository root with Python 3 and n8n 2.50.6 on `PATH`.

  ```bash
  python3 scripts/rehearse_collectors.py
  ```
