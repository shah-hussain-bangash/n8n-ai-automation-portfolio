# n8n AI Automation Portfolio

I build and test n8n workflows for real estate operations, from enquiry intake and Odoo updates to website monitoring and approval-gated publishing. The portfolio includes **24 importable exports**, configuration guides, and execution evidence with the scope of each test.

[Workflow catalog](docs/WORKFLOW_CATALOG.md) · [Evidence index](docs/evidence/README.md) · [Visual gallery](docs/GALLERY.md) · [GitHub profile](https://github.com/shah-hussain-bangash)

## Flagship systems

| System | Verified result | Evidence and setup |
| --- | --- | --- |
| **Real estate lead intake** | In a disposable n8n and Odoo environment, eight overlapping requests with the same key produced one CRM record and one delivery attempt. A controlled loss of the response after the CRM write held retries until an independent CRM read confirmed the record. | [Native Odoo review branch](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/1) · [Recorded CI run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49742427613) · [Lead automation setup](workflows/01-ai-real-estate-lead-management/README.md) |
| **Website intelligence** | The master workflow invoked five collectors through n8n subworkflow calls and passed five integrated fixture scenarios covering healthy and failed sources, partial data, and batching. Provider responses were simulated. | [Orchestrator and import order](workflows/19-master-traffic-orchestrator/README.md) · [Integrated result](docs/evidence/2026-12-15/traffic-suite-integration.json) |
| **Approved LinkedIn publishing** | Two overlapping approvals for one row created one claim in PostgreSQL and one simulated publish request. Nine other restart scenarios covered approval, image persistence, receipts and Sheets write failures. | [Workflow and configuration](workflows/22-social-media-post-automation/README.md) · [Archived overlap result](docs/evidence/2026-12-16/linkedin-overlap-rehearsal.json) · [PR and CI](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/5) |

## End-to-end walkthrough

A property enquiry enters through a website form. The CRM gateway uses a request key to recognize a replay. If the CRM may have accepted a write but its response was lost, the request stays held until reconciliation confirms the record.

```mermaid
flowchart TD
    Input["Property enquiry"] --> Check{"Validate request"}
    Check -->|Valid| Claim{"Claim request key"}
    Check -->|Invalid| Reject["Return validation error"]
    Claim -->|Already completed| Cached["Return saved result"]
    Claim -->|New| Write["Send to n8n and Odoo"]
    Write -->|Confirmed| Save["Record CRM result"]
    Write -->|Uncertain| Hold["Hold for CRM reconciliation"]
```

[Review the native CRM demo and recovery evidence](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/1). The [separate AI lead workflow walkthrough](docs/REAL_ESTATE_LEAD_CASE_STUDY.md) shows the approval and outreach paths using simulated services.

## Reproduce the checks

The hosted suite uses **Node.js 24.22.3**, **n8n 2.50.6**, Python 3, and a disposable **PostgreSQL 16** service for the publishing claim. [Passing GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49743751172) · [CI configuration](.github/workflows/n8n-rehearsals.yml)

Start with the local checks from the repository root. They require Node.js and exercise the exported LinkedIn workflow and approval gates without contacting providers.

```bash
node --test scripts/check_linkedin_reviewed_media.mjs
```

For the n8n rehearsals, install n8n 2.50.6 on your `PATH`. The final command needs the [disposable PostgreSQL fixture](workflows/22-social-media-post-automation/CONFIGURATION.md#publication-claims).

```bash
python3 scripts/rehearse_lead_intake.py
python3 scripts/rehearse_lead_approval.py
python3 scripts/rehearse_uptime.py
python3 scripts/rehearse_collectors.py
python3 scripts/rehearse_linkedin_media_restart.py
```

To review an export in n8n, import its inactive `workflow.json` into a test instance. Use the workflow’s configuration guide to supply test credentials, destination IDs, and subworkflow IDs where applicable.

## Evidence and operating limits

- **Lead intake.** The native CRM gateway proof is in an open review branch and uses a single-host SQLite coordinator. Model classification, Slack approval and customer messaging still require connected verification.
- **Website intelligence.** The integrated fixtures exercise the orchestrator and collector graphs. Live analytics credentials, alerts and throughput still require a connected run.
- **LinkedIn publishing.** The overlap proof used real PostgreSQL and simulated Telegram, LinkedIn and Sheets. Run the [connected acceptance plan](workflows/22-social-media-post-automation/CONNECTED_ACCEPTANCE.md) with authorized test destinations before enabling production triggers.

## Projects

[Browse all 24 workflows and JSON exports](docs/WORKFLOW_CATALOG.md) · [See the historical results and screenshots](docs/evidence/PORTFOLIO_REHEARSALS.md) · [Open the catalog reconciliation](docs/WORKFLOW_CATALOG_RECONCILIATION.md)

## Contribution and attribution

The repository documents workflow integration, test fixtures, reliability fixes, configuration and operational recovery. Individual workflows carry source or template attribution where available. [Shah Hussain Bangash on GitHub](https://github.com/shah-hussain-bangash)
