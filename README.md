# n8n AI Automation Portfolio

I build and verify n8n integrations for real estate operations. The projects show how enquiries, site metrics and AI-generated content move through validation, review, external services and recorded outcomes.

[![Isolated n8n execution](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml/badge.svg?branch=main)](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml)

## Engineering showcase

| Flagship | Business workflow | Verified scope |
| --- | --- | --- |
| [Lead operations](docs/REAL_ESTATE_LEAD_CASE_STUDY.md) | Validate an enquiry, resolve duplicates, draft a response and route approved outreach. | Seven isolated intake and approval cases. A [draft PR](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/1) records three native Odoo 19 cases for rejection, creation and replay. |
| [Website intelligence](workflows/19-master-traffic-orchestrator/README.md) | Collect site and search metrics, correlate them to sites and dates, and prepare a daily summary. | Five integrated fixture scenarios across the orchestrator and collectors. |
| [Approved content publishing](workflows/10-ai-post-generator-publisher/README.md) | Generate text and select media, wait for review, then reconcile the LinkedIn result against the topic row. | Twelve archived n8n scenarios with simulated providers. [Related LinkedIn media integrity change](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/2). |

## End-to-end walkthrough

The real estate lead workflow uses CRM identity and an explicit approval decision to decide what happens to a property enquiry. [Watch the two-minute walkthrough](docs/case-study-assets/n8n_CRM_Evidence_Walkthrough.mp4)

```mermaid
flowchart TD
    Intake["Property enquiry"] --> Validate{"Required fields present?"}
    Validate -->|Yes| CRM["Find, create or update Odoo lead"]
    Validate -->|No| Reject["Reject intake"]
    CRM --> Draft["Classify enquiry and draft follow-up"]
    Draft --> Approval{"Slack approval is true?"}
    Approval -->|Yes| Deliver["Route to email and WhatsApp"]
    Approval -->|No| Review["Keep in review"]
```

In the isolated rehearsal, one approved enquiry created one CRM record and reached both simulated delivery endpoints. Two replays reused that record and sent nothing when approval was false or returned as text. A missing email stopped before the CRM boundary. [Approval report](docs/evidence/2026-12-15/github-actions-run-27/lead-approval.json) · [Intake report](docs/evidence/2026-12-15/github-actions-run-27/lead-intake.json)

## Getting started

1. Clone this repository and open its root directory.
2. Install Python 3 and n8n `2.50.6` in an isolated environment. The hosted rehearsal uses Node.js `24.22.3`. [CI setup](.github/workflows/n8n-rehearsals.yml)
3. Run the structural audit and the lead walkthrough rehearsal.

```bash
python3 scripts/audit_workflow_catalog.py
python3 scripts/rehearse_lead_intake.py
python3 scripts/rehearse_lead_approval.py
```

To import a workflow for a connected test, use its `CONFIGURATION.md` to map credentials and destinations. For website intelligence, import collectors 14–18 before the orchestrator and then map their workflow IDs. [Collector import order](workflows/19-master-traffic-orchestrator/README.md#collector-import-and-mapping-order)

## Technology and integrations

The rehearsal suite runs on n8n and Python with local service fixtures. Odoo Community 19 was exercised in the bounded native CRM rehearsal. Configured integrations also include Google Sheets, GA4, Search Console, Slack, Telegram, LinkedIn, WhatsApp, EspoCRM, Anthropic, OpenAI and Gemini. See the workflow-specific setup before connecting any provider. [Capability matrix](docs/WORKFLOW_CAPABILITY_MATRIX.md)

## Execution evidence

- The catalog audit passed for 24 inactive exports. All 24 matched the fingerprints in the archived portfolio report at the audited revision. [Audit record](docs/evidence/2026-12-16/catalog-audit.json)
- GitHub Actions run #27 repeated 23 isolated cases across six workflows. The repository retains the original JSON and archive checksums. [Run #27 outputs](docs/evidence/2026-12-15/github-actions-run-27/README.md)
- See the detailed results, reproduction commands and evidence gaps for each workflow. [Evidence index](docs/evidence/README.md) · [Historical results and screenshots](docs/evidence/HISTORICAL_RESULTS.md) · [Cloud source reconciliation](docs/WORKFLOW_CATALOG_RECONCILIATION.md)

## Operating boundaries

The exports are inactive. The three flagship systems still need connected end-to-end acceptance in dedicated test destinations. Priorities are CRM approval and delivery receipts, GA4-to-Sheets recovery verification, LinkedIn reconciliation after uncertain provider responses, and measured model evaluation. The pilot protocol defines how to measure handling time and duplicate rates. [CRM pilot and measurement](docs/REAL_ESTATE_LEAD_CASE_STUDY.md#connected-pilot-and-measurement) · [Operations and AI evaluation](docs/OPERATIONS_AND_AI_EVALUATION.md)

## Projects

| Order | Project | Intended outcome | Export |
| --- | --- | --- | --- |
| 01 | [AI Real Estate Lead Management](workflows/01-ai-real-estate-lead-management/README.md) | Qualify property enquiries, check Odoo for duplicates, and request approval for drafted outreach. | [JSON](workflows/01-ai-real-estate-lead-management/workflow.json) |
| 02 | [Lead Management, Outreach and Reporting](workflows/02-lead-management-and-reporting/README.md) | Manage lead follow-up and generate activity reports. | [JSON](workflows/02-lead-management-and-reporting/workflow.json) |
| 03 | [AI Email Reply Management](workflows/03-email-reply-management/README.md) | Classify incoming replies and route them to the appropriate follow-up. | [JSON](workflows/03-email-reply-management/workflow.json) |
| 04 | [WhatsApp Template Campaigns](workflows/04-whatsapp-template-campaigns/README.md) | Prepare and send approved WhatsApp templates. | [JSON](workflows/04-whatsapp-template-campaigns/workflow.json) |
| 05 | [AI Video Generation and Delivery](workflows/05-ai-video-generation/README.md) | Generate and deliver video assets. | [JSON](workflows/05-ai-video-generation/workflow.json) |
| 06 | [Google Sheets Lead CRM](workflows/06-google-sheets-lead-crm/README.md) | Track leads and follow-up activity in Google Sheets. | [JSON](workflows/06-google-sheets-lead-crm/workflow.json) |
| 07 | [Real Estate Lead Agent](workflows/07-real-estate-lead-agent/README.md) | Respond to property enquiries through a lead agent. | [JSON](workflows/07-real-estate-lead-agent/workflow.json) |
| 08 | [WordPress Elementor Subworkflow](workflows/08-wordpress-elementor-subworkflow/README.md) | Run an Elementor workflow as a reusable subworkflow. | [JSON](workflows/08-wordpress-elementor-subworkflow/workflow.json) |
| 09 | [Elementor Chat Agent](workflows/09-elementor-chat-agent/README.md) | Connect an Elementor chat interface to an agent. | [JSON](workflows/09-elementor-chat-agent/workflow.json) |
| 10 | [AI Post Generator and Publisher](workflows/10-ai-post-generator-publisher/README.md) | Draft and publish AI-assisted posts. | [JSON](workflows/10-ai-post-generator-publisher/workflow.json) |
| 11 | [WhatsApp Customer Service Agent](workflows/11-whatsapp-customer-service-agent/README.md) | Handle customer enquiries through a WhatsApp agent. | [JSON](workflows/11-whatsapp-customer-service-agent/workflow.json) |
| 12 | [Facebook Leads to Odoo CRM](workflows/12-facebook-leads-to-odoo/README.md) | Qualify Facebook leads and create Odoo opportunities. | [JSON](workflows/12-facebook-leads-to-odoo/workflow.json) |
| 13 | [Zenith Slack AI Bot](workflows/13-zenith-slack-ai-bot/README.md) | Respond to requests through a Slack AI bot. | [JSON](workflows/13-zenith-slack-ai-bot/workflow.json) |
| 14 | [GA4 Daily Collector](workflows/14-ga4-daily-collector/README.md) | Collect daily Google Analytics metrics. | [JSON](workflows/14-ga4-daily-collector/workflow.json) |
| 15 | [GSC Daily Collector](workflows/15-gsc-daily-collector/README.md) | Collect daily Google Search Console metrics. | [JSON](workflows/15-gsc-daily-collector/workflow.json) |
| 16 | [Website Uptime Monitor](workflows/16-uptime-monitor/README.md) | Check site availability and record downtime alerts. | [JSON](workflows/16-uptime-monitor/workflow.json) |
| 17 | [PageSpeed Performance Monitor](workflows/17-pagespeed-monitor/README.md) | Collect PageSpeed performance results. | [JSON](workflows/17-pagespeed-monitor/workflow.json) |
| 18 | [Keyword Ranking Collector](workflows/18-keyword-ranking/README.md) | Collect keyword ranking data. | [JSON](workflows/18-keyword-ranking/workflow.json) |
| 19 | [Master Traffic Orchestrator](workflows/19-master-traffic-orchestrator/README.md) | Run five collectors and assemble a daily Slack summary. | [JSON](workflows/19-master-traffic-orchestrator/workflow.json) |
| 20 | [EspoCRM Lead Management](workflows/20-espocrm-lead-management/README.md) | Manage lead intake and follow-up in EspoCRM. | [JSON](workflows/20-espocrm-lead-management/workflow.json) |
| 21 | [EspoCRM Email Reply Management](workflows/21-espocrm-email-reply-management/README.md) | Route email replies and update lead records in EspoCRM. | [JSON](workflows/21-espocrm-email-reply-management/workflow.json) |
| 22 | [Social Media Post Automation](workflows/22-social-media-post-automation/README.md) | Prepare and publish social media posts. | [JSON](workflows/22-social-media-post-automation/workflow.json) |
| 23 | [AI Outbound Call Agent](workflows/23-ai-outbound-call-agent/README.md) | Configure an outbound AI calling workflow. | [JSON](workflows/23-ai-outbound-call-agent/workflow.json) |
| 24 | [Multi-site Traffic Monitoring](workflows/24-multi-site-traffic-monitoring/README.md) | Aggregate traffic and monitoring results for multiple sites. | [JSON](workflows/24-multi-site-traffic-monitoring/workflow.json) |

## Visual gallery

Architecture references, dashboard concepts and execution images are labeled by type. [Portfolio gallery](docs/GALLERY.md)

## Author and attribution

Shah Hussain Bangash maintains the workflow adaptations, verification scripts and portfolio evidence. Workflow READMEs record source and template attribution where available. [GitHub profile](https://github.com/shah-hussain-bangash) · [LinkedIn](https://www.linkedin.com/in/shah-hussain-bangash-8b3b87141/)
