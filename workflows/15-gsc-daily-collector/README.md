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

## Supplemental analytics reconciliation reference (29 December 2026)

[32/32 verified synthetic Python cases](../../docs/evidence/2026-12-29/seo-reconciliation-reference.json) · [Reference implementation](../../examples/analytics-audit-comparison/reconciliation-reference/README.md). This separate analysis layer checks supplied date/property/timezone and coverage contracts, zero versus missing reports, query-page opportunities and synthetic CRM cohort counts. It does not execute this collector or modify its inactive export, verify live API data, or claim production traffic gains.

### Daily source configuration review

[Read-only source evidence](../../docs/evidence/2026-12-29/daily-collector-source-review.json) confirms unpublished callable collectors with a three-day calendar window ending yesterday, date-grain data and upsert match-field labels. Visible normalization can default missing metrics to zero. Require verified property/metric identity, finalized coverage, explicit missing/partial/error states and composite site/date upsert acceptance before connected deployment. The public inactive export is unchanged; real traffic and attribution are unverified.
