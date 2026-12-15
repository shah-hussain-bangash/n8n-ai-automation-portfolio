# n8n AI Automation Portfolio

**Workflow engineering · Real estate operations · AI-assisted CRM · SEO intelligence**

[![Isolated n8n execution](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml/badge.svg?branch=main)](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml)

24 importable workflow exports with configuration guides, structural validation and recorded isolated execution evidence.

| Portfolio exports | Structural checks | Latest recorded repeatable suite |
| :---: | :---: | :---: |
| 24 | 24/24 | 23 cases across 6 workflows |

[Project catalog](#projects) · [Execution evidence](docs/evidence/README.md) · [Visual gallery](docs/GALLERY.md) · [Setup](#getting-started)

## Engineering showcase

| CRM & AI lead operations | Website intelligence |
| :--- | :--- |
| [![Google Sheets lead CRM execution results](docs/images/execution-evidence/google-sheets-lead-crm.png)](workflows/06-google-sheets-lead-crm/README.md) | [![Integrated traffic monitoring execution results](docs/images/execution-evidence/traffic-suite-integration.png)](workflows/19-master-traffic-orchestrator/README.md) |
| 12/12 isolated lead identity and follow-up scenarios | 5/5 integrated fixture scenarios across orchestrator and collectors |
| **AI communications** | **Content publishing** |
| [![AI outbound call agent execution results](docs/images/execution-evidence/ai-outbound-call-agent.png)](workflows/23-ai-outbound-call-agent/README.md) | [![Social publishing execution results](docs/images/execution-evidence/social-media-post-automation.png)](workflows/22-social-media-post-automation/README.md) |
| 9/9 isolated call eligibility and completion cases | 8/8 isolated approval and publication cases |

## Verification at a glance

[![Recorded portfolio verification results](docs/images/execution-evidence/portfolio-verification.png)](docs/evidence/README.md)

[Successful GitHub Actions run #26](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49492516339) · [December 15 verification report](docs/evidence/2026-12-15/portfolio-verification.json) · [Per-project evidence index](docs/evidence/README.md)

**Evidence boundary:** execution images and reports document synthetic inputs and simulated provider integrations, not live customer deliveries or production acceptance. Concept images in the gallery are labeled separately.

## Expansion roadmap

[Source-name reconciliation and acceptance checklist](docs/WORKFLOW_CATALOG_RECONCILIATION.md)

The following are proposed additions, not implemented or verified exports. Review source identity, publication authorization and dependencies before importing or testing each candidate.

| Priority | Proposed project | Status |
| ---: | --- | --- |
| 1 | Multi-site SEO audit orchestration | Source review pending |
| 2 | SEO AI analysis | Source review pending |
| 3 | AI-assisted professional outreach | Source review pending |
| 4 | Lead discovery | Source review pending |
| 5 | WhatsApp AI reply and lead qualification | Source review pending |
| 6 | CRM agent performance reporting | Source review pending |
| 7 | Reply capture and routing | Source review pending |
| 8 | Approved outreach delivery | Source review pending |
| 9 | CRM backup | Source review pending |
| 10 | Technical SEO audit | Source review pending |

Each addition requires a sanitized inactive workflow export, project README, architecture documentation, setup instructions, structural validation, isolated execution tests and genuine output evidence. Existing exports and evidence remain unchanged.

## Portfolio expansion review

The current catalog is a curated subset of the automation estate. Candidate additions include dedicated SEO audit modules, prospect intake and response routing, CRM backup and agent performance reporting. Before publishing any additional export, reconcile its source workflow with the existing catalog, verify publication rights, remove credentials and personal data, and capture isolated test evidence. A related project title alone does not establish identical implementation.

## Execution evidence

[Open the evidence index for all 24 workflows](docs/evidence/README.md). It links each project to its recorded run and shows the latest repeatable n8n checks.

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

## Featured workflows

| Workflow | Business problem | Practical test to reproduce |
| --- | --- | --- |
| **[01 · AI Real Estate Lead Management](workflows/01-ai-real-estate-lead-management/README.md)** | Qualify a property enquiry, keep the CRM current, and have a sales manager review AI-drafted outreach. | Submit a synthetic enquiry through the webhook. Inspect the AI classification and draft, record the Slack approval decision, then check the Odoo result. Replay the same enquiry and confirm whether it updates the existing lead or creates a second record. |
| **[16 · Website Uptime Monitor](workflows/16-uptime-monitor/README.md)** | Detect unavailable sites and record an alert for follow-up. | Call the workflow with a healthy test endpoint and a controlled failing endpoint. Inspect the availability classification and the alert row written to a test sheet. |
| **[03 · AI Email Reply Management](workflows/03-email-reply-management/README.md)** | Classify incoming customer replies and route them to sales follow-up. | Send synthetic replies through a test mailbox. Compare the AI intent with the expected route and check the resulting status or notification. |

All 24 exports passed static validation. Workflow 16 also has [recorded local execution evidence](workflows/16-uptime-monitor/first-execution.json). Workflow 01 also has [local intake evidence](workflows/01-ai-real-estate-lead-management/intake-execution.json). A synthetic enquiry with both required fields reached a no-op stand-in for the CRM boundary, while enquiries missing a name or email were rejected before reaching it. This verifies intake validation only. Odoo deduplication, AI classification, Slack approval, and outbound delivery require separate test services. Reproduce with `python3 scripts/rehearse_lead_intake.py`.

The [GitHub Actions execution](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/47263076857) reproduced all 16 fixture scenarios in one run across uptime, lead intake, and the four analytics collectors. The hosted JSON results match the local evidence.

### Verified execution · Analytics collectors

The [collector report](docs/collector-execution-2026-12-04.json) records **10 n8n executions** across GA4, Search Console, PageSpeed and keyword ranking. The workflow guards, data mappings and status nodes ran in n8n. Local fixtures supplied the inputs and provider responses and substituted for Google Sheets. PageSpeed rejects a missing or invalid score before writing. Keyword ranking matches the hostname or a subdomain.

Reproduce with n8n 2.50.6 on `PATH` and `python3 scripts/rehearse_collectors.py`.

### Verified execution · Website uptime monitor

In n8n 2.50.6, a loopback endpoint returned HTTP 200 and was classified as **Up**, an HTTP 503 response was classified as **Down**, and a missing domain was classified as **Unknown** without an HTTP request. The 503 case generated exactly one correctly mapped critical alert. The test used the export's website request, classifier and routing nodes. It supplied test input manually and replaced the Google Sheets boundary with a loopback receiver. Google Sheets authentication and append behavior still need a connected test.

With n8n 2.50.6 installed on `PATH`, run `python3 scripts/rehearse_uptime.py` from the repository root.

### Verified execution · Lead approval and delivery routing

Four [isolated lead approval cases](workflows/01-ai-real-estate-lead-management/approval-execution.json) ran in n8n with loopback stand-ins for Odoo, the model, Slack approval, Brevo and WhatsApp. A new approved enquiry created one record and reached both delivery endpoints. Two replays updated the same record and sent nothing when approval was false or a string. A missing email reached no service. Before the fix, the duplicate route tried to read the lead ID from the unexecuted create branch.

Reproduce with `python3 scripts/rehearse_lead_approval.py`. This exercises routing and field mappings. Live provider authentication, actual human approval and delivery receipts require connected test accounts.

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

Import [collectors 14–18 and master orchestrator 19](workflows/19-master-traffic-orchestrator/README.md#collector-import-and-mapping-order) in the documented order, then reassign the subworkflow destinations in n8n. [Project 24](workflows/24-multi-site-traffic-monitoring/README.md) is a separate multi-site reporting export. Its source filename references 320 sites. One daily transformer passed a 320-row synthetic association test. Live API throughput at that scale remains unverified.

## Publication status

Static validation checked JSON parsing, unique node names and IDs, and valid connection targets. Public exports were sanitized to remove account references and hardcoded contact values. Known incomplete mappings and logic assumptions are documented per workflow.

The published evidence covers static checks on the exports. Runtime behavior, external deliveries, and production performance still require verification.

## Visual gallery

Browse [35 architecture diagrams, dashboard concepts, and historical screenshots](docs/GALLERY.md). The gallery labels each image by type and explains where designs or depicted capabilities extend beyond the workflow exports. Use the project setup and validation files to check the current implementation.
