# n8n AI Automation Portfolio

I build and test n8n workflows for real estate operations, including lead qualification, CRM updates, approval-based outreach, publishing, and website monitoring.

[![Isolated n8n execution](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml/badge.svg?branch=main)](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml)

| Importable exports | Structural checks and evidence fingerprints | Latest recorded repeatable suite |
| ---: | ---: | ---: |
| 24 | 24/24 | 23 cases across six workflows |

[Read the two-minute case study](docs/REAL_ESTATE_LEAD_CASE_STUDY.md) · [Start with the workflow walkthrough](#end-to-end-walkthrough) · [Browse all projects](#projects) · [Open the evidence index](docs/evidence/README.md) · [View the visual gallery](docs/GALLERY.md)

## Engineering showcase

| CRM & AI lead operations | Website intelligence |
| :--- | :--- |
| [![Google Sheets lead CRM execution results](docs/images/execution-evidence/google-sheets-lead-crm.png)](workflows/06-google-sheets-lead-crm/README.md) | [![Integrated traffic monitoring execution results](docs/images/execution-evidence/traffic-suite-integration.png)](workflows/19-master-traffic-orchestrator/README.md) |
| 12/12 isolated lead identity and follow-up scenarios | 5/5 integrated fixture scenarios across orchestrator and collectors |
| **AI communications** | **Content publishing** |
| [![AI outbound call agent execution results](docs/images/execution-evidence/ai-outbound-call-agent.png)](workflows/23-ai-outbound-call-agent/README.md) | [![Social publishing execution results](docs/images/execution-evidence/social-media-post-automation.png)](workflows/22-social-media-post-automation/README.md) |
| 9/9 isolated call eligibility and completion cases | 8/8 isolated approval and publication cases |

## End-to-end walkthrough

The [AI Real Estate Lead Management project](workflows/01-ai-real-estate-lead-management/README.md) receives a property enquiry, checks Odoo for an existing lead, classifies the enquiry and drafts a follow-up, then requests Slack approval before delivery.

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

| Scenario | Recorded result |
| --- | --- |
| New approved enquiry | The workflow created one CRM record and reached both delivery endpoints. |
| Duplicate enquiry with approval denied or returned as text | The two replays updated the same CRM record and reached neither delivery endpoint. |
| Missing email | The workflow rejected the enquiry before calling an external service. |

The [intake evidence](workflows/01-ai-real-estate-lead-management/intake-execution.json) and [approval evidence](workflows/01-ai-real-estate-lead-management/approval-execution.json) used synthetic enquiries and local stand-ins for the CRM, model, Slack, email and WhatsApp. For a connected demo, use the [configuration guide](workflows/01-ai-real-estate-lead-management/CONFIGURATION.md) with test accounts. Capture the n8n execution path, the Slack decision and the CRM result for the same enquiry, then replay it to check that the lead ID stays stable.

### Verified execution · Native Odoo CRM

The lead workflow's native Odoo nodes ran against a disposable Odoo Community 19 database. Three sequential cases verified missing-email rejection, creation of one CRM record and an update to the same record on replay. [Execution report](workflows/01-ai-real-estate-lead-management/odoo-crm-execution.json) · [Reproduction steps](workflows/01-ai-real-estate-lead-management/README.md#reproduce-the-native-odoo-crm-rehearsal)

### Verified locally · Website form to native CRM

A [standalone synthetic enquiry form](examples/website-enquiry/README.md) submits through an actual n8n production webhook to the exported native Odoo search/create/update nodes. Seven HTTP integration checks passed locally, including an independent CRM read after create and sequential replay. A separate browser submission returned `created`, then `updated`; the saved CRM description matched the replay.

[Automated result](examples/website-enquiry/verification.json) · [Browser result](examples/website-enquiry/browser-verification.json) · [Reproduction instructions and limits](examples/website-enquiry/README.md)

![Actual local browser replay result using synthetic data](examples/website-enquiry/browser-updated.jpg)

This is an isolated local demonstration, not a deployed website integration or a complete AI/approval/outreach journey. Concurrent duplicate prevention, AI, human approvals and outbound message delivery remain separate acceptance work.

### First walkthrough · Real estate lead intake

Start with the webhook path using a synthetic Dubai property enquiry, a test Odoo workspace, and a test Slack channel. Check the workflow’s [configuration and review items](workflows/01-ai-real-estate-lead-management/CONFIGURATION.md) before running it. During the first walkthrough, keep outbound email and WhatsApp delivery disabled or route them to test destinations.

A reproducible walkthrough should capture three views from the same execution.

1. **n8n execution** — Show the input and the path taken through validation, duplicate checking, AI classification, and approval.
2. **Human decision** — Capture the draft and the approval or rejection in the test Slack channel.
3. **CRM result** — Capture the Odoo lead result and compare it with what happens when the same enquiry is replayed.

Record the workflow revision, n8n version, run date, expected and observed behavior, and which integrations were simulated. Use synthetic contact details in screenshots and examples.

## Getting started

1. Choose a project from the catalog and read its README and `CONFIGURATION.md`.
2. Import its `workflow.json` into a compatible n8n test instance. Exports are inactive and require configuration.
3. Configure test credentials and destinations, resolve the project’s review items, and run a synthetic input manually. Check the execution and destination records before activating any trigger.

Each project directory contains `README.md`, `CONFIGURATION.md`, `workflow.json`, and `validation.json`. Existing template attribution and source references are retained in the relevant workflows.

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

## Traffic monitoring suite

Import [collectors 14–18 and master orchestrator 19](workflows/19-master-traffic-orchestrator/README.md#collector-import-and-mapping-order) in the documented order, then reassign the subworkflow destinations in n8n. [Project 24](workflows/24-multi-site-traffic-monitoring/README.md) is a separate multi-site reporting export. Its source filename references 320 sites. Load testing at that scale remains unverified.

## Publication status

Static validation checked JSON parsing, unique node names and IDs, and valid connection targets. Public exports were sanitized to remove account references and hardcoded contact values. Known incomplete mappings and logic assumptions are documented per workflow.

The published evidence covers static checks on the exports. Runtime behavior, external deliveries, and production performance still require verification.

## Visual gallery

Browse [35 architecture diagrams, dashboard concepts, and historical screenshots](docs/GALLERY.md). The gallery labels each image by type and explains where designs or depicted capabilities extend beyond the workflow exports. Use the project setup and validation files to check the current implementation.
## Getting started

1. Choose a project below and read its README and `CONFIGURATION.md` for required credentials, destinations and mappings.
2. Import its `workflow.json` into a test n8n instance. The exports are inactive. For the traffic suite, [import and map collectors 14–18 before the master orchestrator](workflows/19-master-traffic-orchestrator/README.md#collector-import-and-mapping-order).
3. Configure test credentials and destinations. Run a synthetic input manually and inspect the execution and destination records before activating triggers.
4. Open the project's `validation.json` and [recorded evidence](docs/evidence/README.md) to compare your results with the tested paths.

## Execution evidence

[![Recorded portfolio verification results](docs/images/execution-evidence/portfolio-verification.png)](docs/evidence/README.md)

| Evidence | What a reviewer can verify |
| --- | --- |
| [Portfolio verification report](docs/evidence/2026-12-15/portfolio-verification.json) | Structural checks and matching evidence fingerprints for all 24 exports, plus recorded output from four rehearsal scripts. |
| [GitHub Actions run #26](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49492516339) | Successful hosted rehearsal job, including execution and artifact retention steps. |
| [Project-by-project execution index](docs/evidence/README.md) | Each recorded result and its scope, including shared evidence for the traffic collectors and orchestrator. |
| [EspoCRM before-and-after report](docs/evidence/2026-12-14/espocrm-lead-management.json) and [export regression](docs/evidence/2026-12-14/espocrm-export-regression.json) | A quoted lead message caused a JSON serialization failure in the original. The local fix passed 4/4 cases and the updated export passed 5/5 regression cases against a simulated CRM. |

### Reproduce the isolated checks

Install Node.js and Python 3. With n8n `2.50.6` on your `PATH`, run these commands from the repository root. The [CI workflow](.github/workflows/n8n-rehearsals.yml) records the Node version and installation command.

```bash
python3 scripts/rehearse_lead_intake.py
python3 scripts/rehearse_lead_approval.py
python3 scripts/rehearse_uptime.py
python3 scripts/rehearse_collectors.py
```

### Remaining verification

- Live credentials and downstream receipts require connected tests in dedicated test accounts. Archived screenshots, reports and CI results cover synthetic inputs and simulated providers.
- The [multi-site traffic export](workflows/24-multi-site-traffic-monitoring/README.md) passed 20 fixture checks, and one transformer matched 320 synthetic rows. Live throughput at that scale remains open.
- See the [workflow catalog review](docs/WORKFLOW_CATALOG_RECONCILIATION.md) for the checklist used to evaluate additional exports.

<details>
<summary>Archived execution results and screenshots</summary>

### GitHub Actions workflow run

Run #7 passed **20 scenarios across six workflows** using n8n 2.50.6 and simulated integrations. [View the run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49292035537) or [open the archived execution JSON](docs/evidence/2026-12-14/README.md#github-actions-run-7).

![Output from GitHub Actions run 7 showing 20 passed scenarios and sample analytics results](docs/images/execution-evidence/github-actions-run-7.png)

### EspoCRM lead management

The original export passed **3 of 4** local scenarios. Quotation marks in a lead message broke the JSON body for CRM creation. The correction shown below passed **4 of 4** during the initial rehearsal. The [updated GitHub export](workflows/20-espocrm-lead-management/workflow.json) then passed **5 of 5** scenarios, including a replay containing quotation marks. Tests used a simulated CRM. [Before-and-after evidence](docs/evidence/2026-12-14/espocrm-lead-management.json) · [Updated export results](docs/evidence/2026-12-14/espocrm-export-regression.json).

![EspoCRM test output comparing the uploaded workflow with the local correction](docs/images/execution-evidence/espocrm-lead-management.png)

### EspoCRM email reply management

The [updated workflow](workflows/21-espocrm-email-reply-management/workflow.json) passed **10 of 10** local routing scenarios. The original export passed **6 of 10** because it sent impossible, out-of-range, and past meeting times to the calendar branch. The corrected workflow asks for a confirmed time when the proposed Dubai date or time is missing, invalid, or in the past. [View the execution evidence](docs/evidence/2026-12-15/espocrm-email-reply-management.json).

![Recorded n8n outcomes for 10 EspoCRM email reply routing scenarios](docs/images/execution-evidence/espocrm-email-reply-management.png)

### Social media post automation

The [updated LinkedIn workflow](workflows/22-social-media-post-automation/workflow.json) passed **8 of 8** isolated scenarios. The original export passed **6 of 8**. The approval step now accepts only boolean `true`, and the sheet records `Posted` only after the publish step returns a valid LinkedIn post reference. [View execution evidence](docs/evidence/2026-12-15/social-media-post-automation.json).

![n8n results showing eight passing LinkedIn approval and publication scenarios](docs/images/execution-evidence/social-media-post-automation.png)

### AI outbound call agent

The [updated export](workflows/23-ai-outbound-call-agent/workflow.json) passed **9 of 9** local n8n scenarios, compared with **1 of 9** for the original. It serializes lead fields for the ElevenLabs request, skips invalid numbers, checks that the call was accepted with a conversation ID, and reaches the sheet-update step only after the simulated conversation completes. Live calling, wait timing, and spreadsheet mappings remain outside the verification. [View execution evidence](docs/evidence/2026-12-15/ai-outbound-call-agent.json).

![Nine isolated n8n execution results for the AI outbound call agent](docs/images/execution-evidence/ai-outbound-call-agent.png)

### Multi-site traffic monitoring

The [corrected export](workflows/24-multi-site-traffic-monitoring/workflow.json) uses n8n item links to match Search Console and GA4 responses to their original sites or properties. It passed **20 of 20** checks with reordered and partial responses, compared with **0 of 20** for the original export. One daily Search Console transformer also matched **320 of 320** reversed synthetic responses. [View execution evidence](docs/evidence/2026-12-15/multi-site-traffic-monitoring.json).

![Multi-site traffic monitoring output showing order, partial-response, and 320-row checks](docs/images/execution-evidence/multi-site-traffic-monitoring.png)

### Master traffic orchestrator

The [updated orchestrator](workflows/19-master-traffic-orchestrator/workflow.json) passed **5 of 5** integrated fixture scenarios, compared with **0 of 5** for the original suite. The two-batch test processed **12 sites**, detected **2 down sites**, and reported **5 alerts**. Collector results are matched by website ID, and the summary uses the full set of processed batches. The [updated uptime collector](workflows/16-uptime-monitor/workflow.json) also passed its three loopback regression checks. [View execution evidence](docs/evidence/2026-12-15/master-traffic-orchestrator.json).

![Master Traffic Orchestrator execution output showing all five n8n scenarios passing](docs/images/execution-evidence/master-traffic-orchestrator.png)

### Integrated traffic suite

The orchestrator and all five uploaded collectors passed **5 of 5** integrated n8n scenarios, including a run across two batches with **11 active sites**. The Search Console collector now reports a successful query with no rows separately from a provider failure. The keyword collector reports provider errors and skips the corresponding ranking write. The updated collector regression suite also passed **13 cases** locally. [View execution evidence](docs/evidence/2026-12-15/traffic-suite-integration.json).

![Integrated traffic suite results showing five passing scenarios with simulated providers](docs/images/execution-evidence/traffic-suite-integration.png)

### AI email reply management

The [updated workflow](workflows/03-email-reply-management/workflow.json) passed **11 of 11** local scenarios, compared with **3 of 11** for the original. It filters out new enquiries, routes callback requests, preserves the lead status when the model response needs review, and sends meeting requests to sales for time confirmation. [View execution evidence](docs/evidence/2026-12-15/ai-email-reply-management.json).

![AI Email Reply Management test output showing all eleven scenarios passing in n8n](docs/images/execution-evidence/ai-email-reply-management.png)

### Lead management, outreach and reporting

The [corrected workflow](workflows/02-lead-management-and-reporting/workflow.json) passed **9 of 9** isolated n8n scenarios. The original passed **1 of 9**. The workflow requires explicit approval and a complete draft, records the two provider receipts separately, and keeps the existing lead status if both submissions fail. Provider responses were simulated. [View execution evidence](docs/evidence/2026-12-15/lead-outreach-reporting.json).

![Nine isolated n8n execution results for lead management and outreach](docs/images/execution-evidence/lead-outreach-reporting.png)

### WhatsApp template campaigns

The [corrected workflow](workflows/04-whatsapp-template-campaigns/workflow.json) passed **8 of 8** isolated n8n scenarios, compared with **1 of 8** for the original. The Google Sheets and CSV paths check opt-in, reject invalid numbers, and deduplicate eligible recipients within each run. The tests used a simulated WOZTELL sender. [View execution evidence](docs/evidence/2026-12-15/whatsapp-template-campaigns.json).

![Eight isolated n8n execution results for WhatsApp template campaigns](docs/images/execution-evidence/whatsapp-template-campaigns.png)

### AI video generation and delivery

The [corrected workflow](workflows/05-ai-video-generation/workflow.json) passed **9 of 9** isolated n8n scenarios, compared with **1 of 9** for the original. It preserves prompts with special characters, stops polling after five checks, and sends a link only after receiving a valid Drive file ID. The tests used a local API and simulated Drive and SMTP. [View execution evidence](docs/evidence/2026-12-15/ai-video-generation-and-delivery.json).

![Nine local execution results for AI Video Generation and Delivery](docs/images/execution-evidence/ai-video-generation-and-delivery.png)

### Google Sheets lead CRM

The [corrected workflow](workflows/06-google-sheets-lead-crm/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It stops on ambiguous intake matches, preserves existing lead IDs and enquiry history, and uses the same lead ID for outreach records and follow-up. The tests used synthetic leads and simulated integrations. [View execution evidence](docs/evidence/2026-12-15/google-sheets-lead-crm.json).

![Twelve isolated execution results for Google Sheets Lead CRM](docs/images/execution-evidence/google-sheets-lead-crm.png)

### Real estate lead agent

The [corrected workflow](workflows/07-real-estate-lead-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. New enquiries create an Odoo opportunity before review, duplicate enquiries keep the existing opportunity ID, and outreach uses the ID returned by Odoo. Native Odoo nodes were exercised against a local test endpoint. [View execution evidence](docs/evidence/2026-12-15/real-estate-lead-agent.json).

![Twelve isolated n8n execution results for the real estate lead agent](docs/images/execution-evidence/real-estate-lead-agent.png)

### WordPress Elementor subworkflow

The [corrected subworkflow](workflows/08-wordpress-elementor-subworkflow/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **3 of 12** for the original. It creates draft pages first, keeps each Elementor layout with its own page, and applies the requested final status only after the save endpoint confirms the page ID. [View execution evidence](docs/evidence/2026-12-15/wordpress-elementor-subworkflow.json).

![Twelve isolated n8n execution results for the WordPress Elementor Subworkflow](docs/images/execution-evidence/wordpress-elementor-subworkflow.png)

### Elementor chat agent

The [corrected workflow](workflows/09-elementor-chat-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **3 of 12** for the original. It sends screenshot data to the model, returns a plan for ordinary chats, and calls the configured builder only for a valid `draft:` request. [View execution evidence](docs/evidence/2026-12-15/elementor-chat-agent.json).

![Twelve local execution results for the Elementor Chat Agent](docs/images/execution-evidence/elementor-chat-agent.png)

### AI post generator and publisher

The [corrected workflow](workflows/10-ai-post-generator-publisher/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It requests approval for the exact post and photo, considers at most three distinct topics per run, and marks a topic used only after receiving a LinkedIn post URN. [View execution evidence](docs/evidence/2026-12-15/ai-post-generator-and-publisher.json).

![Twelve isolated execution results for the AI Post Generator and Publisher](docs/images/execution-evidence/ai-post-generator-and-publisher.png)

### WhatsApp customer service agent

The [corrected workflow](workflows/11-whatsapp-customer-service-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **1 of 12** for the original. It filters inbound events, keeps separate conversation keys for each sender, and checks inventory before recording an explicit order request. [View execution evidence](docs/evidence/2026-12-15/whatsapp-customer-service-agent.json).

![Twelve isolated execution results for the WhatsApp Customer Service Agent](docs/images/execution-evidence/whatsapp-customer-service-agent.png)

### Facebook leads to Odoo CRM

The [corrected workflow](workflows/12-facebook-leads-to-odoo/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **1 of 12** for the original. It reads nested Facebook form data, checks Odoo for duplicate contacts, creates an opportunity on a confirmed no-match, and checks email and WhatsApp consent separately. [View execution evidence](docs/evidence/2026-12-15/facebook-leads-to-odoo.json).

![Twelve isolated execution results for Facebook Leads to Odoo CRM](docs/images/execution-evidence/facebook-leads-to-odoo.png)

### Zenith Slack AI Bot

The [corrected workflow](workflows/13-zenith-slack-ai-bot/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It replies in the originating Slack thread, keeps conversation history scoped to that thread, filters bot events, and checks Slack's reply receipt. [View execution evidence](docs/evidence/2026-12-15/zenith-slack-ai-bot.json).

![Twelve isolated execution results for the Zenith Slack AI Bot](docs/images/execution-evidence/zenith-slack-ai-bot.png)

</details>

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

Browse [35 architecture diagrams, dashboard concepts and historical screenshots](docs/GALLERY.md). The gallery labels the image types and explains where depicted capabilities extend beyond the workflow exports.
