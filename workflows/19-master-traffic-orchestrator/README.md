# Master Traffic Orchestrator

Scheduled Google Sheets website intake, active-site filtering, per-batch GA4/GSC/uptime/PageSpeed/keyword collector calls, status aggregation, workflow logging and Slack reporting.

**Status:** Inactive export. Five local integration scenarios on the December 15 revision passed in n8n 2.50.6 using native subworkflow calls with simulated providers. [Execution evidence](../../docs/evidence/2026-12-15/master-traffic-orchestrator.json).

## Architecture

Entry points: `Daily 06:00 Asia/Dubai`

Integrations: Google Sheets, Five n8n collector subworkflows, Slack.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Review before activation

- Import the five collector workflows first and reselect every Execute Workflow destination; the original installation IDs were removed.
- The workflow is configured for 06:00 Asia/Dubai. Verify the actual schedule after import.
- Use one unique `Website_ID` per active row. The workflow checks the entire active inventory before batching. Blank or duplicate IDs fail the execution before it calls collectors. Collector responses with missing, invalid or duplicate statuses still surface as warnings.
- An empty or inactive Websites tab produces a no-active-websites summary. Verify error notifications and report delivery with connected test destinations.
- Configure the Websites schema, active filter, logging tab, Slack destination and collector credentials before activation.

## Validation

16 nodes and 21 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). The fixture suite covered a healthy run, two batches with mixed collector outcomes, inactive and empty inputs, and a collector returning no results. Google Sheets writes, Slack delivery, and provider access remain outside the integrated test.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Daily 06:00 Asia/Dubai | `n8n-nodes-base.scheduleTrigger` | default |
| Read Websites Tab | `n8n-nodes-base.googleSheets` | default |
| Active = TRUE | `n8n-nodes-base.filter` | default |
| Any Active Websites? | `n8n-nodes-base.if` | default |
| Validate Active Website IDs | `n8n-nodes-base.code` | validate full active inventory |
| KPI Engine | `n8n-nodes-base.code` | default |
| Append Workflow_Log | `n8n-nodes-base.googleSheets` | append |
| Daily Slack Summary | `n8n-nodes-base.slack` | default |
| WF-02 GA4 Daily | `n8n-nodes-base.executeWorkflow` | default |
| WF-04 GSC Daily | `n8n-nodes-base.executeWorkflow` | default |
| WF-06 Uptime | `n8n-nodes-base.executeWorkflow` | default |
| WF-07 PageSpeed | `n8n-nodes-base.executeWorkflow` | default |
| WF-08 Keyword | `n8n-nodes-base.executeWorkflow` | default |
| Wait for Collector Results | `n8n-nodes-base.merge` | append |
| Combine Website Status | `n8n-nodes-base.code` | default |
| Loop Over Websites | `n8n-nodes-base.splitInBatches` | default |

## Source

Prepared from the owner-supplied export `WF-01 Master Traffic Orchestrator.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Reproduce the inventory guard

Run `node --test scripts/rehearse_traffic_inventory.mjs` to evaluate the exported guard and verify that the workflow routes active inventory through it before collection. With n8n 2.50.6 on `PATH`, run `python3 scripts/rehearse_traffic_inventory_n8n.py` to repeat the guard cases in an isolated n8n execution. Both checks use synthetic inventory rows. [Local regression report](../../docs/evidence/2026-12-16/traffic-inventory.json)

The [native n8n result](../../docs/evidence/2026-12-16/traffic-inventory-native.json) was copied byte for byte from [GitHub Actions](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49727773030). The run tested commit `5024a25b00d430bfc8a5e633586186695f9f6706` and accepted the unique 11-row inventory, then rejected duplicate and missing IDs. Artifact SHA-256 `7986f6217c9c97782761bf6f972633acfbd4986b4e260e834db4feccafdc99f4`.

## Reproduce the controller rehearsal

With n8n 2.50.6 on `PATH`, run `python3 scripts/rehearse_traffic_inventory_controller.py` from the repository root. The script imports the controller into a disposable n8n instance and maps the five Execute Workflow nodes to synthetic subworkflows. It exercises the exported filter, inventory guard, batching, joins, and KPI logic. The exported Sheets and Slack expressions run against capture nodes.

The cases cover an 11-site run over two batches, a healthy run, a thrown collector error, an inactive inventory and a failed log destination. The checks compare each website’s status, the final KPI and log mappings, and the single Slack summary. Connected providers, Google Sheets writes and Slack delivery are outside this rehearsal.

## Reproduce the full collector suite

Run `python3 scripts/rehearse_traffic_inventory_suite.py` with n8n 2.50.6 on `PATH`. It imports this controller and the five exported collectors into a disposable n8n instance. The collector graph and its transformations run unchanged. The harness replaces provider responses with deterministic fixtures and replaces external writes with capture nodes using the original field expressions.

Collector results are tied to their paired input website. A missing or different returned ID becomes a warning for the source site, and an unpaired result cannot affect another row. A thrown Execute Workflow error is attributed through that output’s paired input, so the Slack summary names the affected site and collector. It keeps raw child error details in n8n execution history. The mixed case checks a valid empty Search Console response, a quota failure, an HTTP 503 uptime alert, an invalid PageSpeed response, and keyword hostname matching and provider failure. The report records the SHA-256 of all six exports and the controller results.

## Connected acceptance

Use the [connected Sheets and Slack test plan](CONNECTED_ACCEPTANCE.md) to verify one authorized test run from inventory through receipt. The [archived native rehearsal result](../../docs/evidence/2026-12-16/traffic-controller-and-collectors-native.json) records the tested source revisions separately.

## Integrated collector test

All five uploaded collector workflows ran as native n8n subworkflows with simulated providers. All five scenarios passed, including two batches, valid no-data responses, search provider errors, downtime, and a PageSpeed failure. An 11-site case exercised batching and skipped an inactive row. [Read the execution evidence](../../docs/evidence/2026-12-15/traffic-suite-integration.json).

## Collector import and mapping order

Import the collectors below, then import this orchestrator. In each Execute Workflow node, select the corresponding imported workflow and verify its input mapping. GitHub folder numbers and source WF labels are different identifiers; neither assigns n8n installation IDs.

| Orchestrator node | Repository project |
| --- | --- |
| WF-02 GA4 Daily | [14: GA4 Daily Collector](../14-ga4-daily-collector/README.md) |
| WF-04 GSC Daily | [15: GSC Daily Collector](../15-gsc-daily-collector/README.md) |
| WF-06 Uptime | [16: Uptime Monitor](../16-uptime-monitor/README.md) |
| WF-07 PageSpeed | [17: PageSpeed Monitor](../17-pagespeed-monitor/README.md) |
| WF-08 Keyword | [18: Keyword Ranking](../18-keyword-ranking/README.md) |

Keep the orchestrator inactive until each collector has been configured and tested independently. The separate multi-site traffic monitoring project 24 is an alternative export, not an automatically connected dependency.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Sheets-based traffic architecture — Design reference.** Proposed controller and data flow; collector mapping for the actual published suite is documented in project 19.

![Sheets-based traffic architecture](../../docs/images/traffic-designs/sheets-based-traffic-architecture.png)

Related visuals:

- [Google Sheets schema design](../../docs/images/traffic-designs/google-sheets-schema.png) — Design reference. Reference schema includes fields beyond those configured in the exports. Project configuration guides list the actual mapped columns.
- [Traffic implementation overview](../../docs/images/traffic-designs/traffic-implementation-overview.png) — Design reference. Target implementation plan and expected outcomes, not a completed rollout record.
- [Traffic implementation plan](../../docs/images/traffic-designs/traffic-implementation-plan.png) — Design reference. Target implementation plan with schedule and reporting concepts.
- [Traffic rollout roadmap](../../docs/images/traffic-designs/traffic-rollout-roadmap.png) — Design reference. Phased rollout and dashboard planning reference.
- [Traffic practical setup design](../../docs/images/traffic-designs/traffic-practical-setup.png) — Design reference. Proposed PostgreSQL/API setup. Masked credential examples are part of the supplied artwork, not usable credentials.
- [PostgreSQL traffic architecture](../../docs/images/traffic-designs/postgresql-traffic-architecture.png) — Design reference. Alternative PostgreSQL-backed design. Published collectors use Google Sheets; this diagram does not establish a deployed database pipeline.
- [Azure traffic reference architecture](../../docs/images/traffic-designs/azure-traffic-reference.png) — Design reference. Alternative Python/Azure/Power BI design; not an n8n workflow export or verified Azure deployment.

[Browse all 35 images](../../docs/GALLERY.md).
