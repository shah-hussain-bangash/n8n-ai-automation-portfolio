# Historical rehearsal results

These screenshots and results document earlier workflow revisions. Each evidence record describes the runtime, providers and source revision it covered. [Current evidence index](README.md).

### GitHub Actions workflow run

Run #7 passed **20 scenarios across six workflows** using n8n 2.50.6 and simulated integrations. [View the run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49292035537) or [open the archived execution JSON](2026-12-14/README.md#github-actions-run-7).

![Output from GitHub Actions run 7 showing 20 passed scenarios and sample analytics results](../images/execution-evidence/github-actions-run-7.png)

### EspoCRM lead management

The original export passed **3 of 4** local scenarios. Quotation marks in a lead message broke the JSON body for CRM creation. The correction shown below passed **4 of 4** during the initial rehearsal. The [updated GitHub export](../../workflows/20-espocrm-lead-management/workflow.json) then passed **5 of 5** scenarios, including a replay containing quotation marks. Tests used a simulated CRM. [Before-and-after evidence](2026-12-14/espocrm-lead-management.json) · [Updated export results](2026-12-14/espocrm-export-regression.json).

![EspoCRM test output comparing the uploaded workflow with the local correction](../images/execution-evidence/espocrm-lead-management.png)

### EspoCRM email reply management

The [updated workflow](../../workflows/21-espocrm-email-reply-management/workflow.json) passed **10 of 10** local routing scenarios. The original export passed **6 of 10** because it sent impossible, out-of-range, and past meeting times to the calendar branch. The corrected workflow asks for a confirmed time when the proposed Dubai date or time is missing, invalid, or in the past. [View the execution evidence](2026-12-15/espocrm-email-reply-management.json).

![Recorded n8n outcomes for 10 EspoCRM email reply routing scenarios](../images/execution-evidence/espocrm-email-reply-management.png)

### Social media post automation

The [updated LinkedIn workflow](../../workflows/22-social-media-post-automation/workflow.json) passed **8 of 8** isolated scenarios. The original export passed **6 of 8**. The approval step now accepts only boolean `true`, and the sheet records `Posted` only after the publish step returns a valid LinkedIn post reference. [View execution evidence](2026-12-15/social-media-post-automation.json).

![n8n results showing eight passing LinkedIn approval and publication scenarios](../images/execution-evidence/social-media-post-automation.png)

### AI outbound call agent

The [updated export](../../workflows/23-ai-outbound-call-agent/workflow.json) passed **9 of 9** local n8n scenarios, compared with **1 of 9** for the original. It serializes lead fields for the ElevenLabs request, skips invalid numbers, checks that the call was accepted with a conversation ID, and reaches the sheet-update step only after the simulated conversation completes. Live calling, wait timing, and spreadsheet mappings remain outside the verification. [View execution evidence](2026-12-15/ai-outbound-call-agent.json).

![Nine isolated n8n execution results for the AI outbound call agent](../images/execution-evidence/ai-outbound-call-agent.png)

### Multi-site traffic monitoring

The [corrected export](../../workflows/24-multi-site-traffic-monitoring/workflow.json) uses n8n item links to match Search Console and GA4 responses to their original sites or properties. It passed **20 of 20** checks with reordered and partial responses, compared with **0 of 20** for the original export. One daily Search Console transformer also matched **320 of 320** reversed synthetic responses. [View execution evidence](2026-12-15/multi-site-traffic-monitoring.json).

![Multi-site traffic monitoring output showing order, partial-response, and 320-row checks](../images/execution-evidence/multi-site-traffic-monitoring.png)

### Master traffic orchestrator

The [updated orchestrator](../../workflows/19-master-traffic-orchestrator/workflow.json) passed **5 of 5** integrated fixture scenarios, compared with **0 of 5** for the original suite. The two-batch test processed **12 sites**, detected **2 down sites**, and reported **5 alerts**. Collector results are matched by website ID, and the summary uses the full set of processed batches. The [updated uptime collector](../../workflows/16-uptime-monitor/workflow.json) also passed its three loopback regression checks. [View execution evidence](2026-12-15/master-traffic-orchestrator.json).

![Master Traffic Orchestrator execution output showing all five n8n scenarios passing](../images/execution-evidence/master-traffic-orchestrator.png)

### Integrated traffic suite

The orchestrator and all five uploaded collectors passed **5 of 5** integrated n8n scenarios, including a run across two batches with **11 active sites**. The Search Console collector now reports a successful query with no rows separately from a provider failure. The keyword collector reports provider errors and skips the corresponding ranking write. The updated collector regression suite also passed **13 cases** locally. [View execution evidence](2026-12-15/traffic-suite-integration.json).

![Integrated traffic suite results showing five passing scenarios with simulated providers](../images/execution-evidence/traffic-suite-integration.png)

### AI email reply management

The [updated workflow](../../workflows/03-email-reply-management/workflow.json) passed **11 of 11** local scenarios, compared with **3 of 11** for the original. It filters out new enquiries, routes callback requests, preserves the lead status when the model response needs review, and sends meeting requests to sales for time confirmation. [View execution evidence](2026-12-15/ai-email-reply-management.json).

![AI Email Reply Management test output showing all eleven scenarios passing in n8n](../images/execution-evidence/ai-email-reply-management.png)

### Lead management, outreach and reporting

The [corrected workflow](../../workflows/02-lead-management-and-reporting/workflow.json) passed **9 of 9** isolated n8n scenarios. The original passed **1 of 9**. The workflow requires explicit approval and a complete draft, records the two provider receipts separately, and keeps the existing lead status if both submissions fail. Provider responses were simulated. [View execution evidence](2026-12-15/lead-outreach-reporting.json).

![Nine isolated n8n execution results for lead management and outreach](../images/execution-evidence/lead-outreach-reporting.png)

### WhatsApp template campaigns

The [corrected workflow](../../workflows/04-whatsapp-template-campaigns/workflow.json) passed **8 of 8** isolated n8n scenarios, compared with **1 of 8** for the original. The Google Sheets and CSV paths check opt-in, reject invalid numbers, and deduplicate eligible recipients within each run. The tests used a simulated WOZTELL sender. [View execution evidence](2026-12-15/whatsapp-template-campaigns.json).

![Eight isolated n8n execution results for WhatsApp template campaigns](../images/execution-evidence/whatsapp-template-campaigns.png)

### AI video generation and delivery

The [corrected workflow](../../workflows/05-ai-video-generation/workflow.json) passed **9 of 9** isolated n8n scenarios, compared with **1 of 9** for the original. It preserves prompts with special characters, stops polling after five checks, and sends a link only after receiving a valid Drive file ID. The tests used a local API and simulated Drive and SMTP. [View execution evidence](2026-12-15/ai-video-generation-and-delivery.json).

![Nine local execution results for AI Video Generation and Delivery](../images/execution-evidence/ai-video-generation-and-delivery.png)

### Google Sheets lead CRM

The [corrected workflow](../../workflows/06-google-sheets-lead-crm/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It stops on ambiguous intake matches, preserves existing lead IDs and enquiry history, and uses the same lead ID for outreach records and follow-up. The tests used synthetic leads and simulated integrations. [View execution evidence](2026-12-15/google-sheets-lead-crm.json).

![Twelve isolated execution results for Google Sheets Lead CRM](../images/execution-evidence/google-sheets-lead-crm.png)

### Real estate lead agent

The [corrected workflow](../../workflows/07-real-estate-lead-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. New enquiries create an Odoo opportunity before review, duplicate enquiries keep the existing opportunity ID, and outreach uses the ID returned by Odoo. Native Odoo nodes were exercised against a local test endpoint. [View execution evidence](2026-12-15/real-estate-lead-agent.json).

![Twelve isolated n8n execution results for the real estate lead agent](../images/execution-evidence/real-estate-lead-agent.png)

### WordPress Elementor subworkflow

The [corrected subworkflow](../../workflows/08-wordpress-elementor-subworkflow/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **3 of 12** for the original. It creates draft pages first, keeps each Elementor layout with its own page, and applies the requested final status only after the save endpoint confirms the page ID. [View execution evidence](2026-12-15/wordpress-elementor-subworkflow.json).

![Twelve isolated n8n execution results for the WordPress Elementor Subworkflow](../images/execution-evidence/wordpress-elementor-subworkflow.png)

### Elementor chat agent

The [corrected workflow](../../workflows/09-elementor-chat-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **3 of 12** for the original. It sends screenshot data to the model, returns a plan for ordinary chats, and calls the configured builder only for a valid `draft:` request. [View execution evidence](2026-12-15/elementor-chat-agent.json).

![Twelve local execution results for the Elementor Chat Agent](../images/execution-evidence/elementor-chat-agent.png)

### AI post generator and publisher

The [corrected workflow](../../workflows/10-ai-post-generator-publisher/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It requests approval for the exact post and photo, considers at most three distinct topics per run, and marks a topic used only after receiving a LinkedIn post URN. [View execution evidence](2026-12-15/ai-post-generator-and-publisher.json).

![Twelve isolated execution results for the AI Post Generator and Publisher](../images/execution-evidence/ai-post-generator-and-publisher.png)

### WhatsApp customer service agent

The [corrected workflow](../../workflows/11-whatsapp-customer-service-agent/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **1 of 12** for the original. It filters inbound events, keeps separate conversation keys for each sender, and checks inventory before recording an explicit order request. [View execution evidence](2026-12-15/whatsapp-customer-service-agent.json).

![Twelve isolated execution results for the WhatsApp Customer Service Agent](../images/execution-evidence/whatsapp-customer-service-agent.png)

### Facebook leads to Odoo CRM

The [corrected workflow](../../workflows/12-facebook-leads-to-odoo/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **1 of 12** for the original. It reads nested Facebook form data, checks Odoo for duplicate contacts, creates an opportunity on a confirmed no-match, and checks email and WhatsApp consent separately. [View execution evidence](2026-12-15/facebook-leads-to-odoo.json).

![Twelve isolated execution results for Facebook Leads to Odoo CRM](../images/execution-evidence/facebook-leads-to-odoo.png)

### Zenith Slack AI Bot

The [corrected workflow](../../workflows/13-zenith-slack-ai-bot/workflow.json) passed **12 of 12** isolated n8n scenarios, compared with **0 of 12** for the original. It replies in the originating Slack thread, keeps conversation history scoped to that thread, filters bot events, and checks Slack's reply receipt. [View execution evidence](2026-12-15/zenith-slack-ai-bot.json).

![Twelve isolated execution results for the Zenith Slack AI Bot](../images/execution-evidence/zenith-slack-ai-bot.png)
