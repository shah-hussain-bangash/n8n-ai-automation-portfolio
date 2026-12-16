# Keyword Ranking Collector

Callable SerpApi search compares organic results with a supplied domain and stores the matched rank, keyword and date in Google Sheets.

**Status:** Sanitized workflow export for configuration and review. Inactive by default. [Fixture execution evidence](../../docs/collector-execution-2026-12-04.json) covers mapping and routing. The isolated regression test verifies exact hostname and subdomain matching and ignores mentions of the domain in unrelated paths. External provider authentication and sheet writes require a connected test.

## Architecture

Entry points: `Execute Workflow Trigger`

Integrations: SerpApi, Google Sheets, Parent n8n workflow.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- Requires Website_ID, Domain and Keyword from a caller and a configured SerpApi credential.
- Ranking uses exact hostname or subdomain matching. Configure the intended search market and verify representative keywords.
- The search requests up to 100 results, but this does not establish a complete or location-independent ranking. Configure country, language and device as required.
- Successful searches without a matching domain return an unranked result. Provider errors return a collector warning and skip the ranking upsert. [Integrated suite evidence](../../docs/evidence/2026-12-15/traffic-suite-integration.json).

## Validation

9 nodes and 8 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). Local fixtures verified ranked results, unranked results, missing input, and a provider error.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Execute Workflow Trigger | `n8n-nodes-base.executeWorkflowTrigger` | default |
| Has Keyword? | `n8n-nodes-base.if` | default |
| SERP Search | `n8n-nodes-base.httpRequest` | default |
| Find Rank | `n8n-nodes-base.code` | default |
| Keyword response usable? | `n8n-nodes-base.if` | default |
| Status Upstream Error | `n8n-nodes-base.code` | default |
| Upsert Keyword_Rankings | `n8n-nodes-base.googleSheets` | appendOrUpdate |
| Status OK | `n8n-nodes-base.set` | default |
| Status Skipped | `n8n-nodes-base.set` | default |

## Source

Prepared from the owner-supplied export `WF-08 Keyword Ranking.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No production performance metrics or screenshots are claimed.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Subworkflow call with site and keyword |
| Control | Scheduled parent |
| Expected output | Found status and ranking position |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Call the collector with one keyword and a test domain. Check a ranked hostname match and a valid search result with no matching domain.
3. Simulate a provider error and verify the ranking write is skipped. Adjust market, language or device assumptions before comparing results across environments.

### Evidence and reproduction

- Run the shared collector rehearsal. The archived scenarios use simulated search results and sheet writes. [Shared traffic suite](../../docs/evidence/2026-12-15/traffic-suite-integration.json).
- Run these isolated rehearsals from the repository root with Python 3 and n8n 2.50.6 on `PATH`.

  ```bash
  python3 scripts/rehearse_collectors.py
  ```
