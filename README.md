# n8n AI Automation Portfolio

**Central audit and transactional outbox:** [47/47 PostgreSQL reference checks passed](docs/N8N_AUDIT_OUTBOX_POSTGRES_2026-12-30.md), covering atomic persistence, concurrency, retry, simulated receipt deduplication, escalation and restart recovery. No live notification or production acceptance. [Evidence](docs/evidence/2026-12-30/n8n-audit-outbox-postgres.json).

**Enterprise incident monitoring:** [40/40 local fixture tests, 11/11 native checks and 72/72 output assertions](docs/N8N_INCIDENT_MONITORING_2026-12-30.md). Sanitized audit events, incident transitions, duplicate alerts and stale coverage. No live dispatch or production acceptance. [Evidence](docs/evidence/2026-12-30/n8n-incident-monitoring-native.json).

**Network security and TLS:** [22/22 isolated native checks passed](docs/N8N_NETWORK_SECURITY_FINAL_2026-12-30.md), covering private networks, file-mounted key loading, TLS certificate/protocol checks, native owner session and anonymous denial. Production acceptance remains blocked. [Evidence](docs/evidence/2026-12-30/n8n-network-security-final.json).

**PostgreSQL recovery rehearsal:** [14/14 isolated native checks and 36/36 output assertions](docs/N8N_POSTGRESQL_RECOVERY_2026-12-30.md) — PostgreSQL 16.16, clean database restore, original-key credential recovery, wrong-key rejection, and official n8n 2.50.6 → 3.7.7 copy-forward. Synthetic only; no production acceptance. [Machine-readable evidence](docs/evidence/2026-12-30/n8n-postgresql-recovery.json).

I build and test n8n workflows for real estate operations, including lead qualification, CRM updates, approval-based outreach, publishing, and website monitoring.

[![Isolated n8n execution](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml/badge.svg?branch=main)](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/workflows/n8n-rehearsals.yml)

| Documented projects | Core importable exports | Core structural checks and evidence fingerprints | Earlier repeatable core suite |
| ---: | ---: | ---: | ---: |
| 42 | 24 | 24/24 | 23 cases across six workflows |

**30 December 2026 consolidated review:** [42-project readiness audit](docs/PORTFOLIO_READINESS_2026-12-30.md) · [Machine-readable evidence](docs/evidence/2026-12-30/portfolio-integrity-audit.json) — 42/42 catalog entries, 180/180 file-link occurrences, 63/63 scoped inactive exports, 12/12 newer suite fingerprints and hosted runs matched. 536 local Code-node checks, 29 SQLite cases, 170 native checks and 1,236 recorded assertions across those suites. [Automated integrity gate](.github/workflows/portfolio-readiness.yml) added; no blanket production acceptance.\n\n**Earlier isolated follow-up evidence:** 47/47 native cases across reliability, SEO/analytics, CRM review, editorial/backup and authenticated backup loopback suites, plus 21/21 editorial safety decision cases and one inactive import check. Separate local and hosted SQLite reference suites passed 21/21 publisher, 27/27 monitoring watchdog, 29/29 Drive transfer and 29/29 lead reconciliation reference cases, plus 32/32 SEO analytics reconciliation and 35/35 raw sitemap and technical crawl reference cases (Python). See the [verification dashboard](docs/AUDIT_STATUS.md) for scope, pending tests and source-vs-production distinctions. [Production-readiness and audit close-out](docs/PRODUCTION_READINESS.md) lists project gates, operational blockers and the time-bound Pinterest shutdown.

**SEO measurement candidate:** [37/37 local synthetic Code-node checks](docs/evidence/2026-12-30/seo-raw-report-candidate.json) for an [inactive GA4 and Search Console raw-report example](examples/analytics-audit-comparison/raw-report-candidate/README.md). [8/8 isolated native checks](docs/evidence/2026-12-30/seo-raw-report-native-n8n.json) with 25 terminal assertions in n8n 2.50.6. No connected provider or production acceptance.

**Technical SEO candidate:** [44/44 local synthetic Code-node checks](docs/evidence/2026-12-30/seo-crawl-coverage-candidate.json) for [inactive crawl coverage and internal-link evidence](examples/technical-seo-fixtures/crawl-coverage-candidate/README.md). [11/11 isolated native checks](docs/evidence/2026-12-30/seo-crawl-coverage-native-n8n.json) with 46 terminal assertions. No live crawl or connected acceptance.

**Organic opportunity candidate:** [39/39 local synthetic Code-node checks](docs/evidence/2026-12-30/seo-organic-opportunity-candidate.json) for [inactive keyword and content review prioritization](examples/content-keyword-fixtures/organic-opportunity-candidate/README.md). [13/13 isolated native checks](docs/evidence/2026-12-30/seo-organic-opportunity-native-n8n.json) with 53 terminal assertions. No traffic forecast or connected acceptance.

**PageSpeed candidate:** [41/41 local synthetic Code-node checks](docs/evidence/2026-12-30/seo-raw-performance-candidate.json) for [inactive URL-device performance evidence](examples/pagespeed-cwv-fixtures/raw-performance-candidate/README.md). [13/13 isolated native checks](docs/evidence/2026-12-30/seo-raw-performance-native-n8n.json) with 55 terminal assertions. No live performance or connected acceptance.

**SEO scoring candidate:** [40/40 local synthetic Code-node checks](docs/evidence/2026-12-30/seo-evidence-lifecycle-candidate.json) for [inactive evidence-based scoring and issue lifecycle](examples/seo-scoring-lifecycle/evidence-lifecycle-candidate/README.md). [13/13 isolated native checks](docs/evidence/2026-12-30/seo-evidence-lifecycle-native-n8n.json) with 54 terminal assertions. No actual site score or connected acceptance.

**Strict SEO advisory candidate (Project 37):** [Inactive workflow and setup](examples/advisory-storage-contract/strict-advisory-candidate/README.md) · [48/48 local checks](docs/evidence/2026-12-30/seo-strict-advisory-candidate.json). Evidence-bound structured recommendations, bounded synthetic prompt/response, deterministic P0 review, and no execution/publishing authority. No real model calls; native rehearsal documented below.

**Atomic SEO storage candidate (Project 37):** [Inactive validation workflow and SQLite reference](examples/advisory-storage-contract/atomic-storage-candidate/README.md) · [27/27 Code-node and 29/29 SQLite checks](docs/evidence/2026-12-30/seo-atomic-storage-candidate.json). Six-table atomic transaction and exact replay/reconciliation; no production database; native planning rehearsal documented below.

**Coverage-aware SEO reporting and error candidate (Project 38):** [Inactive workflow and setup](examples/seo-reporting-error-fixtures/coverage-reporting-candidate/README.md) · [52/52 local checks](docs/evidence/2026-12-30/seo-coverage-reporting-candidate.json). Scope reconciliation, P0 review, strict synthetic event replay/grouping, and all-mode test suppression. No notification or logging integration; native rehearsal documented below.

**CRM cohort reconciliation (Project 39):** [Inactive workflow and setup](examples/crm-activity-reporting/cohort-reconciliation-candidate/README.md) · [42/42 local checks](docs/evidence/2026-12-30/crm-activity-cohort-candidate.json). Closed Dubai reporting windows, deduplicated synthetic events, coverage and weighted team-only rates. No individual ranks, live CRM calls or writes; native rehearsal documented below.

[Read the two-minute case study](docs/REAL_ESTATE_LEAD_CASE_STUDY.md) · [Start with the workflow walkthrough](#end-to-end-walkthrough) · [Browse all projects](#projects) · [Open the evidence index](docs/evidence/README.md) · [View audit status and open gaps](docs/AUDIT_STATUS.md) · [View the visual gallery](docs/GALLERY.md)

## Portfolio video

[![Watch the AI Automation Projects portfolio walkthrough on YouTube](docs/images/portfolio-video-thumbnail.jpg)](https://youtu.be/Gh3Ifq2hQuM)

[Watch the AI Automation Projects portfolio walkthrough on YouTube](https://youtu.be/Gh3Ifq2hQuM)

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

The website form and CRM run in disposable local services. Direct-webhook concurrency, AI drafting quality, authenticated human approval and external delivery remain separate acceptance work.

### Durable request tracking and uncertain-delivery recovery

The local gateway now commits a request claim before calling n8n. Completed requests return a cached response; changed payloads conflict, and processing or unknown deliveries hold the same normalized email. Browser retries retain their request ID across a page reload. Independent CRM marker reconciliation can confirm an uncertain write without resending it.

Eight controlled regression tests passed, together with seven real-service delivery/recovery scenarios and the seven baseline HTTP checks. A separate browser check retained one request ID and one CRM record through repeated submission and reload. Fault injection is identified explicitly; it is not evidence of a real provider outage.

[Recovery contract and limits](examples/website-enquiry/DELIVERY-RECOVERY.md) · [Delivery report](examples/website-enquiry/delivery-verification.json) · [Browser retry evidence](examples/website-enquiry/delivery-browser-verification.json)

Protection is limited to workers sharing this single-host gateway ledger. Direct n8n calls bypass it.

### Verified in CI · Odoo lead to approved test email

With a synthetic enquiry, n8n wrote to a disposable Odoo database and a separate read confirmed the CRM record ID. The approval ledger bound the draft text and recipient to that ID. GitHub Actions confirmed exactly one email in a disposable Mailpit inbox, matched its message ID, recipient, subject and body, and blocked unapproved, edited and replayed delivery attempts. The run also passed 27 enquiry unit tests. The reviewer was simulated. Authenticated staging approval and external delivery remain pending.

[Archived JSON](docs/evidence/2026-12-16/website-crm-and-approval.json) · [CI run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49773546971) · [Reproduce the workflow](examples/website-enquiry/APPROVAL-REHEARSAL.md)

### Verified recovery · Ledger backup and safe restore

A restored enquiry ledger stays quarantined. Accepted receipts are preserved, unfinished work is held, and the application refuses to resume delivery from the restored copy. The reviewed revision passed **34 enquiry tests**, including **seven recovery cases**, plus a disposable CRM and SMTP rehearsal. The backup scope is the local SQLite enquiry ledger. Production recovery objectives and external reconciliation still require an operating-owner exercise.

[Recovery guide](docs/LEDGER-BACKUP-RESTORE.md) · [PR #30](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/30) · [Passing CI](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49995166916) · [Team pilot measurement guide](docs/WEBSITE-ENQUIRY-PILOT-MEASUREMENT.md)

### Verified in n8n Cloud · Enquiry intake validation

One manual run in an unpublished n8n Cloud draft accepted a valid synthetic enquiry and rejected two inputs, one with a missing email and one outside the fixture domain. The Odoo nodes were disconnected during this run.

[Execution screenshots, test workflow and replay instructions](docs/evidence/2026-12-16/n8n-cloud-intake-dry-run.md)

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

- Live credentials and downstream receipts require connected tests in dedicated test accounts. Archived screenshots, reports and CI results cover synthetic inputs in disposable services and simulated providers.
- The [multi-site traffic export](workflows/24-multi-site-traffic-monitoring/README.md) passed 20 fixture checks, and one transformer matched 320 synthetic rows. Live throughput at that scale remains open.
- See the [workflow catalog review](docs/WORKFLOW_CATALOG_RECONCILIATION.md) for the checklist and latest name/alias reconciliation used to evaluate additional exports.
- [67-entry inventory reconciliation snapshot](docs/WORKFLOW_CATALOG_RECONCILIATION.md#reconciliation-snapshot--29-december-2026): name/alias and editor-design review completed for the earlier inventory, excluding two Slack entries. Source definitions and connected validation remain outstanding for most follow-up examples; the 42-project portfolio is not a production activation count.
- [Operational monitoring audit — 29 December 2026](docs/evidence/2026-12-29/website-monitoring-trigger-review.json): three saved scheduled runs succeeded at the trigger only. Follow-up canvas review confirmed zero outgoing trigger connections in each saved revision. Version history confirmed the published trigger is disconnected; the current draft has two triggers and deactivated intake/logging components. An [offline completion-gate rehearsal](examples/monitoring-completion-gate/README.md) passed 18 local checks; a subsequent [native n8n rehearsal](docs/evidence/2026-12-29/reliability-native-n8n.json) verified the inactive import and complete synthetic terminal result. Production repair and connected validation remain pending. This is not evidence of traffic growth.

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

| ID | Project | What it does | Recorded evidence | Export |
| --- | --- | --- | --- | --- |
| 01 | [AI Real Estate Lead Management](workflows/01-ai-real-estate-lead-management/README.md) | Validate a property enquiry, look up the Odoo lead, then create or update it. Classify the enquiry and route an approved follow-up to delivery. | [4 approval cases](workflows/01-ai-real-estate-lead-management/approval-execution.json) · [29/29 lead reconciliation reference](docs/evidence/2026-12-29/lead-safety-reference.json) · [Source control review](docs/evidence/2026-12-29/lead-source-control-review.json) | [JSON](workflows/01-ai-real-estate-lead-management/workflow.json) · [Reference](workflows/01-ai-real-estate-lead-management/lead-safety-reference/README.md) |
| 02 | [Lead Management, Outreach and Reporting](workflows/02-lead-management-and-reporting/README.md) | Manage lead follow-up, require approval before outreach, and record provider receipts so reporting reflects the observed outreach status. | [9/9 cases](docs/evidence/2026-12-15/lead-outreach-reporting.json) | [JSON](workflows/02-lead-management-and-reporting/workflow.json) |
| 03 | [AI Email Reply Management](workflows/03-email-reply-management/README.md) | Classify incoming email replies and route callback requests, meeting enquiries, and other follow-up paths. | [11/11 cases](docs/evidence/2026-12-15/ai-email-reply-management.json) | [JSON](workflows/03-email-reply-management/workflow.json) |
| 04 | [WhatsApp Template Campaigns](workflows/04-whatsapp-template-campaigns/README.md) | Read candidate recipients from Google Sheets or CSV, enforce opt-in and deduplication, then route eligible recipients to a WhatsApp template. | [8/8 cases](docs/evidence/2026-12-15/whatsapp-template-campaigns.json) | [JSON](workflows/04-whatsapp-template-campaigns/workflow.json) |
| 05 | [AI Video Generation and Delivery](workflows/05-ai-video-generation/README.md) | Serialize prompts for video generation, poll for completion with limits, and confirm that a finished asset reaches Google Drive. | [9/9 cases](docs/evidence/2026-12-15/ai-video-generation-and-delivery.json) | [JSON](workflows/05-ai-video-generation/workflow.json) |
| 06 | [Google Sheets Lead CRM](workflows/06-google-sheets-lead-crm/README.md) | Identify leads in Google Sheets, handle duplicate enquiries, and track approval and follow-up activity. | [12/12 cases](docs/evidence/2026-12-15/google-sheets-lead-crm.json) | [JSON](workflows/06-google-sheets-lead-crm/workflow.json) |
| 07 | [Real Estate Lead Agent](workflows/07-real-estate-lead-agent/README.md) | Qualify a real estate enquiry, look up and write the Odoo lead, and gate follow-up delivery on approval and channel results. | [12/12 cases](docs/evidence/2026-12-15/real-estate-lead-agent.json) | [JSON](workflows/07-real-estate-lead-agent/workflow.json) |
| 08 | [WordPress Elementor Subworkflow](workflows/08-wordpress-elementor-subworkflow/README.md) | Create WordPress Elementor pages as drafts and use a matching Elementor save receipt to confirm the result. | [12/12 cases](docs/evidence/2026-12-15/wordpress-elementor-subworkflow.json) | [JSON](workflows/08-wordpress-elementor-subworkflow/workflow.json) |
| 09 | [Elementor Chat Agent](workflows/09-elementor-chat-agent/README.md) | Turn Elementor chat requests and screenshot context into a design plan, then send a draft-only request to the builder. | [12/12 cases](docs/evidence/2026-12-15/elementor-chat-agent.json) | [JSON](workflows/09-elementor-chat-agent/workflow.json) |
| 10 | [AI Post Generator and Publisher](workflows/10-ai-post-generator-publisher/README.md) | Prepare social copy and images, route drafts to Telegram for review, and check the LinkedIn publication receipt. | [12/12 native cases](docs/evidence/2026-12-15/ai-post-generator-and-publisher.json) · [21/21 transactional reference](docs/evidence/2026-12-29/publisher-safety-reference.json) · [Source control review](docs/evidence/2026-12-29/publisher-source-control-review.json) | [JSON](workflows/10-ai-post-generator-publisher/workflow.json) · [Reference](workflows/10-ai-post-generator-publisher/publisher-safety/README.md) |
| 11 | [WhatsApp Customer Service Agent](workflows/11-whatsapp-customer-service-agent/README.md) | Identify WhatsApp senders, validate order information, and handle repeated requests in the customer-service flow. | [12/12 cases](docs/evidence/2026-12-15/whatsapp-customer-service-agent.json) | [JSON](workflows/11-whatsapp-customer-service-agent/workflow.json) |
| 12 | [Facebook Leads to Odoo CRM](workflows/12-facebook-leads-to-odoo/README.md) | Map Facebook lead fields into Odoo, look for an existing record, and check consent before routing follow-up. | [12/12 cases](docs/evidence/2026-12-15/facebook-leads-to-odoo.json) | [JSON](workflows/12-facebook-leads-to-odoo/workflow.json) |
| 13 | [Zenith Slack AI Bot](workflows/13-zenith-slack-ai-bot/README.md) | Reply to Slack requests in the original thread while keeping conversation context separate across threads. | [12/12 cases](docs/evidence/2026-12-15/zenith-slack-ai-bot.json) | [JSON](workflows/13-zenith-slack-ai-bot/workflow.json) |
| 14 | [GA4 Daily Collector](workflows/14-ga4-daily-collector/README.md) | Collect daily sessions and active users from GA4 for use in the combined traffic report. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [Source review](docs/evidence/2026-12-29/daily-collector-source-review.json) | [JSON](workflows/14-ga4-daily-collector/workflow.json) |
| 15 | [GSC Daily Collector](workflows/15-gsc-daily-collector/README.md) | Collect Search Console search metrics and handle empty results or upstream errors separately. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [Source review](docs/evidence/2026-12-29/daily-collector-source-review.json) | [JSON](workflows/15-gsc-daily-collector/workflow.json) |
| 16 | [Website Uptime Monitor](workflows/16-uptime-monitor/README.md) | Probe site availability and route healthy, failing, or missing endpoint results to the monitoring summary. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [27/27 supplemental watchdog cases](docs/evidence/2026-12-29/monitoring-watchdog-reference.json) | [JSON](workflows/16-uptime-monitor/workflow.json) |
| 17 | [PageSpeed Performance Monitor](workflows/17-pagespeed-monitor/README.md) | Collect site performance scores and distinguish missing input from a PageSpeed provider error. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [Source review](docs/evidence/2026-12-29/pagespeed-source-control-review.json) | [JSON](workflows/17-pagespeed-monitor/workflow.json) |
| 18 | [Keyword Ranking Collector](workflows/18-keyword-ranking/README.md) | Collect keyword ranking results and distinguish an absent result from an upstream error. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [Source review and regression](docs/evidence/2026-12-30/keyword-ranking-source-review.json) | [JSON](workflows/18-keyword-ranking/workflow.json) |
| 19 | [Master Traffic Orchestrator](workflows/19-master-traffic-orchestrator/README.md) | Run the five traffic collectors as subworkflows, batch their outputs, and assemble the Slack monitoring summary. | [Shared traffic suite](docs/evidence/2026-12-15/traffic-suite-integration.json) · [Cloud revision comparison](docs/evidence/2026-12-30/master-traffic-orchestrator-source-review.json) | [JSON](workflows/19-master-traffic-orchestrator/workflow.json) |
| 20 | [EspoCRM Lead Management](workflows/20-espocrm-lead-management/README.md) | Create or update an EspoCRM lead and safely serialize enquiry text when it contains quotation marks. | [5/5 cases](docs/evidence/2026-12-14/espocrm-export-regression.json) | [JSON](workflows/20-espocrm-lead-management/workflow.json) |
| 21 | [EspoCRM Email Reply Management](workflows/21-espocrm-email-reply-management/README.md) | Route customer email replies in EspoCRM and ask for confirmation when a proposed Dubai meeting time is missing, invalid, or past. | [10/10 cases](docs/evidence/2026-12-15/espocrm-email-reply-management.json) | [JSON](workflows/21-espocrm-email-reply-management/workflow.json) |
| 22 | [Social Media Post Automation](workflows/22-social-media-post-automation/README.md) | Apply a boolean approval gate to LinkedIn publishing and record the posted status only after receiving a valid post reference. | [8/8 cases](docs/evidence/2026-12-15/social-media-post-automation.json) | [JSON](workflows/22-social-media-post-automation/workflow.json) |
| 23 | [AI Outbound Call Agent](workflows/23-ai-outbound-call-agent/README.md) | Check outbound-call eligibility, validate phone inputs, and record completion only after the simulated provider reports a completed conversation. | [9/9 cases](docs/evidence/2026-12-15/ai-outbound-call-agent.json) | [JSON](workflows/23-ai-outbound-call-agent/workflow.json) |
| 24 | [Multi-site Traffic Monitoring](workflows/24-multi-site-traffic-monitoring/README.md) | Associate GA4 and Search Console results with the original site even when upstream responses arrive out of order or omit a result. | [20 checks and 320 linked rows](docs/evidence/2026-12-15/multi-site-traffic-monitoring.json) | [JSON](workflows/24-multi-site-traffic-monitoring/workflow.json) |
| 25 | [DPD Organic Social Traffic & Campaign Measurement](examples/dpd-organic-social/README.md) | Prepare approval-gated social drafts, reconcile real campaign schedules and delivery, and read GA4 attribution. | [Implementation history](examples/dpd-organic-social/README.md) | [Drafts and measurement exports](#project-25--dubai-property-development-organic-social-traffic) |
| 26 | [Landbot QA Webhook Receipt](examples/landbot-qa-webhook/README.md) | Receive a synthetic POST from Landbot and inspect the captured body in n8n Cloud. | [Captured payload and replay](examples/landbot-qa-webhook/README.md#recorded-qa-evidence) | [JSON](examples/landbot-qa-webhook/workflow.json) |
| 27 | [AI Editorial Topic Queue](examples/ai-editorial-topic-queue/README.md) | Generate structured, duplicate-checked topic candidates for a separate publishing workflow. | [15 local fixture and structural checks](examples/ai-editorial-topic-queue/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/editorial-backup-native-n8n.json) · [21 safety decision cases](docs/evidence/2026-12-29/editorial-safety-native-n8n.json) | [JSON](examples/ai-editorial-topic-queue/workflow.json) · [Advisory gate](examples/ai-editorial-topic-queue/editorial-safety-review.json) |
| 28 | [CRM Backup File Receiver](examples/crm-backup-file-receiver/README.md) | Receive an authenticated backup-file POST and upload it to a test Google Drive destination. | [Configuration review and eight static checks](examples/crm-backup-file-receiver/README.md#verified-evidence-and-limitations) · [Native import](docs/evidence/2026-12-29/editorial-backup-native-n8n.json) · [Authenticated loopback and integrity](docs/evidence/2026-12-29/crm-backup-loopback-native-n8n.json) · [Acknowledgement configuration review](docs/evidence/2026-12-29/crm-backup-acknowledgement-review.json) | [Illustrative JSON](examples/crm-backup-file-receiver/workflow.json) |
| 29 | [Offline SEO Audit Orchestration Rehearsal](examples/seo-audit-orchestration-rehearsal/README.md) | Rehearse multi-site audit batching and error isolation using synthetic stage results. | [14 local checks](examples/seo-audit-orchestration-rehearsal/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Source controls](docs/evidence/2026-12-30/seo-master-orchestrator-source-controls.json) | [Illustrative JSON](examples/seo-audit-orchestration-rehearsal/workflow.json) |
| 30 | [Offline Website Health and Crawl Planning](examples/website-health-fixtures/README.md) | Classify synthetic homepage, robots and sitemap statuses and prepare bounded deduplicated crawl lists. | [9 local checks](examples/website-health-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Health source controls](docs/evidence/2026-12-30/seo-website-health-source-controls.json) | [Illustrative JSON](examples/website-health-fixtures/workflow.json) |
| 31 | [Offline Technical SEO Findings](examples/technical-seo-fixtures/README.md) | Classify normalized synthetic technical audit evidence and aggregate findings. | [11 local checks](examples/technical-seo-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [35/35 crawl reference](docs/evidence/2026-12-29/technical-crawl-reference.json) · [Technical source controls](docs/evidence/2026-12-30/seo-technical-source-controls.json) | [Illustrative JSON](examples/technical-seo-fixtures/workflow.json) · [Reference](examples/technical-seo-fixtures/crawl-reference/README.md) |
| 32 | [Offline On-Page SEO Findings](examples/on-page-seo-fixtures/README.md) | Classify normalized metadata, heading, alt and bounded link-status fixtures. | [9 local checks](examples/on-page-seo-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [On-page source controls](docs/evidence/2026-12-30/seo-on-page-source-controls.json) | [Illustrative JSON](examples/on-page-seo-fixtures/workflow.json) |
| 33 | [Offline Content and Keyword Opportunities](examples/content-keyword-fixtures/README.md) | Classify content review signals and synthetic search-performance opportunities. | [9 local checks](examples/content-keyword-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Content/keyword source controls](docs/evidence/2026-12-30/seo-content-keyword-source-controls.json) | [Illustrative JSON](examples/content-keyword-fixtures/workflow.json) |
| 34 | [Offline Search and Analytics Audit Comparison](examples/analytics-audit-comparison/README.md) | Compare reported synthetic search periods and distinguish analytics summary and landing-page outcomes. | [13 local checks](examples/analytics-audit-comparison/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [32/32 reconciliation reference](docs/evidence/2026-12-29/seo-reconciliation-reference.json) · [GSC source controls](docs/evidence/2026-12-30/seo-gsc-source-controls.json) · [GA4 source controls](docs/evidence/2026-12-30/seo-ga4-source-controls.json) | [Illustrative JSON](examples/analytics-audit-comparison/workflow.json) · [Reference](examples/analytics-audit-comparison/reconciliation-reference/README.md) |
| 35 | [Offline SEO Scoring and Issue Lifecycle](examples/seo-scoring-lifecycle/README.md) | Compare weighted synthetic audit categories and distinguish issue changes from unavailable coverage. | [14 local checks](examples/seo-scoring-lifecycle/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Source review](docs/evidence/2026-12-30/seo-scoring-source-controls.json) | [Illustrative JSON](examples/seo-scoring-lifecycle/workflow.json) |
| 36 | [Offline PageSpeed and Core Web Vitals Audit](examples/pagespeed-cwv-fixtures/README.md) | Rehearse bounded mobile/desktop performance reports and separate field and lab assessments. | [15 local checks](examples/pagespeed-cwv-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Source review](docs/evidence/2026-12-29/pagespeed-source-control-review.json) · [Detailed source controls](docs/evidence/2026-12-30/seo-pagespeed-source-controls.json) | [Illustrative JSON](examples/pagespeed-cwv-fixtures/workflow.json) |
| 37 | [Offline SEO Advisory and Storage Contract](examples/advisory-storage-contract/README.md) | Validate synthetic model recommendations and rehearse idempotent reporting persistence. | [11 code checks](examples/advisory-storage-contract/validation.json), [5 SQLite checks](examples/advisory-storage-contract/storage-validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [AI source controls](docs/evidence/2026-12-30/seo-ai-analysis-source-controls.json) · [Storage source controls](docs/evidence/2026-12-30/seo-database-storage-source-controls.json) | [Illustrative JSON](examples/advisory-storage-contract/workflow.json) |
| 38 | [Offline SEO Reporting and Error Handling](examples/seo-reporting-error-fixtures/README.md) | Prepare review-only critical alerts, report counts and normalized deduplicated error groups. | [15 local checks](examples/seo-reporting-error-fixtures/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) · [Error source controls](docs/evidence/2026-12-30/seo-error-handler-source-controls.json) · [Reporting source controls](docs/evidence/2026-12-30/seo-reporting-source-controls.json) | [Illustrative JSON](examples/seo-reporting-error-fixtures/workflow.json) |
| 39 | [Offline CRM Activity Reporting](examples/crm-activity-reporting/README.md) | Produce coverage-aware synthetic CRM activity summaries and stable period record keys. | [12 local checks](examples/crm-activity-reporting/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/crm-review-native-n8n.json) | [Illustrative JSON](examples/crm-activity-reporting/workflow.json) |
| 40 | [Offline Organization Criteria Matching](examples/organization-criteria-matching/README.md) | Filter fictional organization rows against normalized criteria and hold results for review. | [12 local checks](examples/organization-criteria-matching/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/crm-review-native-n8n.json) | [Illustrative JSON](examples/organization-criteria-matching/workflow.json) |
| 41 | [Offline Cross-Channel Reply Pool Review](examples/reply-pool-review/README.md) | Hold fictional matched replies for human review, prioritize opt-out and deduplicate replayed events. | [15 local checks](examples/reply-pool-review/validation.json) · [Native rehearsal](docs/evidence/2026-12-29/crm-review-native-n8n.json) | [Illustrative JSON](examples/reply-pool-review/workflow.json) |
| 42 | [Offline Drive File Routing and Quota Guard](examples/drive-quota-guard/README.md) | Review fictional file-created events, deduplicate replay and hold transfers when provider quota is exhausted. | [15 local checks](examples/drive-quota-guard/validation.json) · [Native n8n rehearsal](docs/evidence/2026-12-29/reliability-native-n8n.json) · [Saved error review](docs/evidence/2026-12-29/drive-trigger-quota-review.json) · [Polling configuration review](docs/evidence/2026-12-29/drive-polling-configuration-review.json) · [29/29 transfer reference](docs/evidence/2026-12-29/drive-transfer-reference.json) | [Illustrative JSON](examples/drive-quota-guard/workflow.json) · [Reference](examples/drive-quota-guard/transfer-reference/README.md) |

The evidence column links to the recorded scenario for each core project. Those reports identify which integrations were simulated. The social campaign and Landbot sections also link to separately observed Cloud executions.

### Project 25 · Dubai Property Development organic social traffic

**Implementation case study — Phases 1–24, recorded through 26 December 2026.** This project extends the portfolio with a real-world, human-approved organic social campaign for DubaiPropertyDevelopment.com. It combines n8n draft preparation and read-only GA4 measurement with manual platform scheduling and independently checked delivery states.

| Component | Last recorded implementation status |
| --- | --- |
| Facebook and Instagram | Dedicated DPD accounts; 22 planned content tags reconciled as 3 published, 9 scheduled, 6 held by the Facebook monthly link allowance and 4 awaiting Instagram media attachment. Phase 25 asset recovery located the original candidate batch; upload, creative/link verification and scheduling remain pending. |
| LinkedIn | Company app verified; Community Management API review pending. Publishing remains held. |
| Pinterest | Five draft concepts and graphics prepared; owner confirmed the existing Zenith Developers account in Phase 25. Owner approved all five exact graphics, captions, links and 27–31 December 7:30 PM Dubai schedules. Dedicated public board created and verified; all five uploaded native drafts confirmed. Owner-approved free Business conversion completed; the same profile, board and all five drafts were verified and the future-publishing control is available. Final revised copy and tracked destinations were explicitly approved and entered against the five existing graphics. Pinterest confirmed all five future schedules (27–31 December at 7:30 PM as displayed). The UAE account and Dubai client context were used; Pinterest did not display a separate timezone label. Phase 26 updated the same private manual measurement workflow to reconcile confirmed schedules and partition attribution by pre-schedule, scheduled day and later dates; seven synthetic checks and an authenticated GA4 execution passed. The saved code was verified after reopening. Future publication and attributable human traffic remain unverified. |
| GA4 and n8n | Daily Facebook scheduled monitor succeeded on 24–25 December; weekly organic-social report published with a Wednesday 10 AM Dubai trigger and successful manual runs. Authenticated two-week reconciliation returned preliminary campaign-attributed rows through 25 December. Phase 24 reviewed the saved report and independently rechecked published Meta content; platform link-click counts were unavailable, so attribution is not proof of distinct human visitors, qualified leads or sustained growth. |
| Safety and portability | Exact-content human approval, distinct UTM tags, inactive credential-free public examples, disabled staging publishers and read-only reporting. No paid promotion, SEO changes, artificial traffic or public credentials, private identifiers or raw analytics. |

[Repeatable Pinterest evidence](docs/evidence/README.md#pinterest-schedule-and-attribution-regression) covers the eight allowed Dubai reporting slots, six blocked cases and five synthetic GA4 reconciliation cases.

Phase 27: the existing private Pinterest measurement workflow was published with eight planned daily 10 AM Dubai checks (28 December 2026–4 January 2027), a production-only exact-date guard, and successful manual-report regression. The first three scheduled runs succeeded on 28, 29 and 30 December at 10:00 AM Dubai time and returned `no_report_rows` for 17–27, 17–28 and 17–29 December respectively. [Third scheduled execution](docs/evidence/2026-12-30/pinterest-third-scheduled-run.json). Pinterest publication remains independently unverified. Manual deactivation is due after the final check. [First scheduled execution](docs/evidence/README.md#first-scheduled-pinterest-ga4-run) · [Second scheduled execution](docs/evidence/README.md#second-scheduled-pinterest-ga4-run--29-december-2026). [Inactive credential-free Pinterest export](examples/dpd-organic-social/ga4-pinterest-draft-measurement.json).

[Full implementation history and evidence](examples/dpd-organic-social/README.md) · [Daily monitoring export](examples/dpd-organic-social/ga4-monitoring.json) · [Weekly report export](examples/dpd-organic-social/ga4-weekly-report.json) · [Launch reconciliation export](examples/dpd-organic-social/ga4-launch-reconciliation.json)

| Draft workflow | What a manual run produces | Import |
| --- | --- | --- |
| Week Two Draft Review | 11 held Facebook and Instagram review items with distinct tracking links. | [JSON](examples/dpd-organic-social/week-two-draft-review.json) |
| LinkedIn Organic Draft Queue | 7 held LinkedIn review items with distinct tracking links. | [JSON](examples/dpd-organic-social/linkedin-organic-draft-queue.json) |
| Pinterest and Instagram Draft Review | 10 held visual briefs, five per platform, with distinct tracking links. | [JSON](examples/dpd-organic-social/pinterest-instagram-draft-review.json) |

All four new exports passed an [n8n CLI import check](docs/evidence/README.md#social-draft-and-landbot-import-check). GitHub Actions imported them into a disposable database, exported them again, and verified matching node settings and connections with every workflow still inactive.

The three imports preserve the source Code node logic and use synthetic copy in place of unpublished captions and creative briefs. A [GitHub Actions execution in n8n](docs/evidence/README.md#social-draft-execution-check) verified **28 held items** with unique IDs and tracking links within each workflow. These examples have no social publishing nodes.

### Project 26 · Landbot QA Webhook Receipt

The test listener captured all four synthetic enquiry fields from the unpublished Landbot form, including the leading plus in the phone number. Replay sent the same values. A missing email stopped at the Landbot form. The public export separately passed a [loopback HTTP check](docs/evidence/README.md#landbot-receiver-http-verification) in n8n 2.50.6. Follow the [import and replay guide](examples/landbot-qa-webhook/README.md) to reproduce the controlled handoff.

The portfolio documents **42 projects**, including **24 core exports** with their existing structural and CI evidence, plus additional examples with individually labeled validation scope. See the [evidence index](docs/evidence/README.md) for each example’s source, import and execution status.

## Visual gallery

Browse [35 architecture diagrams, dashboard concepts and historical screenshots](docs/GALLERY.md). The gallery labels the image types and explains where depicted capabilities extend beyond the workflow exports.

### Native SEO and analytics compatibility review

The first native test uncovered a synthetic URL parsing compatibility issue. The eight affected illustrative examples now pass 91 existing local checks in both normal Node and simulated missing-global modes. [Failure and regression evidence](docs/evidence/2026-12-29/seo-native-compatibility-review.json). [Corrected native retest](docs/evidence/2026-12-29/seo-analytics-native-n8n.json) passed **20/20** import/execution cases and **42/42** terminal assertions across Projects 29–38 in disposable n8n 2.50.6. No actual provider integration or SEO impact is claimed.

### Native CRM reporting and review rehearsal

[Execution evidence](docs/evidence/2026-12-29/crm-review-native-n8n.json) verifies **9/9** cases and **46/46** terminal assertions across Projects 39–41 in disposable n8n 2.50.6: partial cohort reporting, legitimate zero-count handling, organization conflict exclusion, opt-out precedence and conflicting replay rejection. No outreach, writes, actual provider access or production validation.

**SEO component audit:** [Consolidated SEO automation readiness](docs/SEO_AUTOMATION_READINESS.md) — 13 named workflows with selected source-control reviews and 165 recorded synthetic predicate checks. Expected flaws reproduced; no connected production acceptance or SEO outcome claimed.

**Native strict SEO advisory (Project 37):** [Verified evidence](docs/evidence/2026-12-30/seo-strict-advisory-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52704919755) — 14/14 checks and 102 terminal assertions in disposable n8n 2.50.6. No model invocation, production changes or traffic impact claim.

**Native atomic SEO storage planning (Project 37):** [Verified evidence](docs/evidence/2026-12-30/seo-atomic-storage-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52705988509) — 14/14 checks and 98 terminal assertions in n8n 2.50.6, independent 27/27 validator and 29/29 SQLite tests repeated in CI. No n8n database writes or connected production acceptance.

**Native coverage-aware SEO reporting and error handling (Project 38):** [Verified evidence](docs/evidence/2026-12-30/seo-coverage-reporting-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52707434983) — 15/15 native checks, 143 terminal assertions, 52 local checks repeated in CI. No notification, persistence or production acceptance.

**Native CRM activity cohort reconciliation (Project 39):** [Verified evidence](docs/evidence/2026-12-30/crm-activity-cohort-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52708895131) — 14/14 native checks, 136 terminal assertions, 42 local checks repeated in CI. No connected CRM or production acceptance.

**Evidence-aware B2B organization qualification (Project 40):** [Inactive candidate](examples/organization-criteria-matching/qualification-candidate/README.md) · [50/50 local fixture checks](docs/evidence/2026-12-30/b2b-organization-qualification-candidate.json) — suppression precedence, conflict holds, deterministic review ranking and disposition reconciliation. No real data, AI provider, prospect extraction, outreach or production acceptance; native candidate verification is linked below.

**Native B2B organization qualification (Project 40):** [Permanent evidence](docs/evidence/2026-12-30/b2b-organization-qualification-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52710705926). 15/15 native checks (one inactive import and fourteen seeded executions, including two expected rejections), 128 recorded assertions, and 50/50 local tests repeated in CI. Disposable n8n 2.50.6; no real organization or individual information, provider calls, outreach, writes or production acceptance. Dependency and action deprecation warnings require separate review.

**Cross-channel reply lifecycle (Project 41):** [Inactive candidate](examples/reply-pool-review/lifecycle-candidate/README.md) · [54/54 local checks](docs/evidence/2026-12-30/cross-channel-reply-lifecycle-candidate.json) — channel-scoped replay, opt-out precedence, declared channel coverage, freshness and permission guards. Review-only, preclassified fictional events; native verification recorded below. No actual messages, AI inference, outreach, writes or production acceptance.

**Native cross-channel reply lifecycle (Project 41):** [Permanent evidence](docs/evidence/2026-12-30/cross-channel-reply-lifecycle-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52711916899). 18/18 native checks (one inactive import and seventeen executions, including four rejected inputs), 173 recorded terminal assertions and 54/54 local tests repeated in CI. Disposable n8n 2.50.6; no actual messages, provider calls, CRM writes, follow-up scheduling or production acceptance. Runtime dependency and action deprecation warnings require separate review.

**Quota-aware transfer planning (Project 42):** [Inactive n8n candidate](examples/drive-quota-guard/transfer-planning-candidate/README.md) · [62/62 local checks](docs/evidence/2026-12-30/drive-quota-transfer-planning-candidate.json) — per-scope quota and byte budgets, freshness and retry review, route safety, conflict and declared integrity reconciliation. Native verification recorded below; no real provider calls, storage writes or quota repair.

**Native quota-aware transfer planning (Project 42):** [Permanent evidence](docs/evidence/2026-12-30/drive-quota-transfer-planning-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52714566794). 22/22 native checks (one inactive import and twenty-one executions, including four rejected inputs), 223 recorded terminal assertions and 62/62 local tests repeated in CI. Disposable n8n 2.50.6; no actual bytes, Drive API calls, quota reservation, transfers, writes or deletion. Runtime dependency and action deprecation warnings require separate review.

**Native PostgreSQL audit outbox:** [Inactive workflow lab](examples/runtime-audit-outbox-native/README.md) · [25/25 verified checks](docs/evidence/2026-12-30/n8n-audit-outbox-native-postgres.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52741052105) — least-privilege roles, native transactional ingestion, lost acknowledgement reconciliation, receipt deduplication and complete audit history. Disposable pinned images and fictional credentials; no real notifications, TLS or production acceptance. Previous runtime vulnerability gate remains open.

**Centralized retry and dead-letter recovery:** [Inactive candidate](examples/runtime-retry-recovery/README.md) · [54/54 local fixtures; 742 assertions](docs/evidence/2026-12-30/n8n-retry-recovery-candidate.json) — bounded retry eligibility, lease expiry, replay conflict rejection, ambiguous non-idempotent work review and approved recovery planning. No real Error Trigger, scheduled retry execution, persistence, provider calls or production acceptance; native verification pending.

**Native centralized retry and dead-letter recovery:** [Permanent evidence](docs/evidence/2026-12-30/n8n-retry-recovery-native.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52744021068) — 20/20 native checks, 19/19 complete terminal output matches, 171 recorded assertions and 54/54 local fixtures repeated in CI. Corrected Code-node language metadata after two failed native attempts; reducer and fixtures unchanged. Isolated n8n 3.7.7; no real Error Trigger, persistent queues, scheduled retry, provider actions or production acceptance.

**Durable PostgreSQL retry queue:** [Reference schema and harness](examples/runtime-retry-queue-postgres/README.md) · [73/73 database checks](docs/evidence/2026-12-30/n8n-retry-queue-postgres.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745007576) — real competing claim/settlement transactions, row-lock skipping, stale lease protection, rollback and restart persistence. PostgreSQL 16.16 isolated reference, not a connected n8n workflow or production deployment. Prior runtime security gate remains open.

**Native PostgreSQL retry queue integration:** [Inactive workflows](examples/runtime-retry-queue-native/README.md) · [43/43 verified checks](docs/evidence/2026-12-30/n8n-retry-queue-native-postgres.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52745645695) — 19 native scenarios, login-bound worker fencing, restricted submission/recovery/reaper privileges, durable dead letters and stored-history reconciliation. Isolated pinned n8n 3.7.7/PostgreSQL 16.16, no live queue, provider actions, TLS, production approval authorization or security acceptance.

**Operational state backup and continuity:** [Isolated rehearsal](examples/runtime-operational-continuity/README.md) · [46/46 verified checks](docs/evidence/2026-12-30/n8n-operational-continuity.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52746825186) — corruption rejection, atomic restore, exact nine-table recovery, effective ACL and ownership reconciliation, restored retry and simulated alert receipt continuity. No production backup, PITR, actual provider reconciliation, RTO/RPO or security acceptance.

**Authenticated encrypted backup and PITR:** [Isolated lab](examples/runtime-encrypted-pitr/README.md) · [60/60 checks](docs/evidence/2026-12-30/n8n-encrypted-backup-pitr.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52747538998) — AES-256-GCM, tamper rejection, review-only dependency-aware retention, actual physical base backup/WAL replay to a named read-only restore point. No actual off-site backup, managed keys, deletion, production RTO/RPO or security acceptance.

**Secret rotation and signed release evidence:** [Isolated reference](examples/runtime-security-rotation/README.md) · [58/58 checks](docs/evidence/2026-12-30/n8n-secret-rotation-release-guard.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52748398919) — authenticated backup key rewrap, two-key fixture evidence validation, real SCRAM password rotation and targeted session termination. Historical five HIGH findings remain unresolved; no fresh scan, live n8n credential rotation, production approval or deployment.

**Native n8n credential rotation:** [Inactive read-only fixture workflows](examples/runtime-native-credential-rotation/README.md) · [30/30 checks](docs/evidence/2026-12-30/n8n-native-credential-rotation.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52750427760) — 11 native execution outcomes, eight reads and three revoked-credential authentication failures. Same-ID replacement on 2.50.6, forward execution on 3.7.7, unrelated credential and read-only permissions retained. No live credential rotation, vault, TLS, production acceptance or fresh security scan.

**Fresh dependency scan and release gate:** [Reference lab](examples/runtime-fresh-release-gate/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-fresh-dependency-release-gate.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52751473371) — 31/31 gate regressions and two fresh digest-bound Trivy scans; restricted 5 HIGH and upstream 6 HIGH, both NO-GO. All historical severe findings persist; no compatible dependency remediation or deployment authorization.

**Parser dependency compatibility assessment:** [Read-only reference](examples/runtime-parser-remediation/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-parser-dependency-compatibility.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52752509346) — 25/25 regression checks, 1,739 installed manifests, 10 parent declarations; none admits the indicated fixed parser directly or a parent upgrade under all current ancestor constraints. Five historical HIGH findings remain unresolved; release remains NO-GO.

**Parser input boundary and exposure inventory:** [Inactive workflow](examples/runtime-parser-input-boundary/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-parser-input-boundary.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52753473181) — 67/67 local/hosted checks, 423 input assertions; 78 workflow exports, 791 nodes and 76 exports with static review flags. No live exposure or native n8n verification, upstream patch or production acceptance.

**Native parser input protection:** [Permanent evidence](docs/evidence/2026-12-30/n8n-parser-input-boundary-native.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52754347284) — 30/30 checks, 29/29 exact terminal output matches and 290 assertions; all 67 local fixture/inventory tests repeated in CI. Nine accepted, twenty rejected fictional native cases; no production parser invocation, ingress boundary or vulnerability closure. Release remains NO-GO.

**Authenticated webhook ingress reference:** [Loopback HTTP lab](examples/runtime-webhook-ingress/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-authenticated-webhook-ingress.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52755783143) — 59/59 checks, 442 assertions, exact-body HMAC and bounded requests, durable SQLite replay protection across 12 concurrent requests and server restart. No live n8n forwarding, TLS, external service, retention or production acceptance.

**Native authenticated webhook integration:** [Inactive fixture](examples/runtime-webhook-native/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-authenticated-webhook-native.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52756620628) — 92/92 checks (59 HTTP regressions and 33 native checks), actual authenticated n8n webhook and four exact PostgreSQL receipts, concurrent replay prevention and ambiguous-delivery review without automatic resend. Disposable internal network, no production provider, TLS, raw-payload recovery or production acceptance.

**Enterprise API rate limiting and overload reference:** [Loopback lab](examples/runtime-rate-limit/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-runtime-rate-limit.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52757815963) — 101/101 checks and 681 assertions, authenticated rolling source/global admission, atomic concurrency, retry hints, persistent limits and bounded worker slots. Single-host fixture only; no native n8n forwarding, production traffic or release acceptance. Release remains NO-GO.

**Native enterprise rate limiting integration:** [Private rehearsal](examples/runtime-rate-limit-native/README.md) · [Permanent evidence](docs/evidence/2026-12-30/n8n-runtime-rate-limit-native.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52759337328) — 138/138 checks (101 HTTP/admission regressions and 37 native checks), 14 exact actual PostgreSQL receipts, 3 admitted and 3 throttled in each concurrent source/global test, worker saturation/recovery and fail-closed storage faults. Isolated lab only, no distributed limit, public TLS, production capacity or release acceptance. Release remains NO-GO.

**Distributed API quota coordination:** [Private PostgreSQL lab](examples/runtime-distributed-rate/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-distributed-rate-coordinator.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52905155551) — 132/132 checks (101 prior regressions and 31 shared-coordinator checks), two independent gateway processes, 3 admitted and 3 throttled in each concurrent case, persistent quotas after gateway/coordinator restart and fail-closed database outage. 16 local fixture receipts; no distributed replay, native downstream forwarding, multi-host transport or production acceptance. Release remains NO-GO.

**Distributed idempotency and atomic receipt transaction:** [Private PostgreSQL lab](examples/runtime-distributed-idempotency/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-distributed-idempotency.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52905866426) — 166/166 checks (132 previous regressions and 34 new checks), eight exact centralized receipts, six concurrent copies yielded one accepted/two duplicate/three throttled, atomic quota/receipt rollback and restart persistence. No downstream forwarding or production exactly-once acceptance. Release remains NO-GO.

**Transactional outbox and fenced worker recovery:** [Private fixture](examples/runtime-transactional-outbox/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-transactional-outbox.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52907134021) — 206/206 checks (166 regressions and 40 new checks), five exact receipt/outbox pairs, two confirmed simulated destination effects and three dead-lettered events, atomic enqueue rollback, competing claims, lease fencing, bounded retry and database restart recovery. No external provider or native n8n delivery, production acceptance or release clearance.

**Native transactional outbox delivery:** [Inactive native workflow and fixture](examples/runtime-outbox-native/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-native-transactional-outbox.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52909734603) — 247/247 checks (206 regressions and 41 native checks), three exact native PostgreSQL receipts, four outbox rows (three delivered/one dead-lettered), active lease fencing, discarded acknowledgement recovery and actual n8n container stop/restart. No external provider, production acceptance or release clearance.

**Dead-letter review and controlled replay:** [Role-separated private fixture](examples/runtime-dead-letter-review/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-dead-letter-review.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52911226032) — 254/254 checks (206 regressions and 48 new checks), seven review requests, 19 exact audit transitions, three controlled replays and one reconciliation without resend. Approval expiry, role separation, audit rollback and one-time execution passed. Simulated approval roles and fixture destination only; native integration, human approval UI, production acceptance and release clearance pending.

**Native n8n dead-letter approval and audit:** [Private native integration](examples/runtime-dead-letter-native/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-native-dead-letter-review.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52912917871) — 298/298 checks (254 regressions and 44 native checks), three exact native PostgreSQL receipts, five outbox rows, 14 audit transitions, two approved replays and one reconciliation without resend. Native restart and audit rollback passed. Simulated approval roles, no live provider, production acceptance or release clearance.


**Operational metrics and incident lifecycle:** [Private PostgreSQL fixture](examples/runtime-observability/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-operational-metrics.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52915226196) — 293/293 checks (254 fixture regressions and 39 new checks), four fictional accepted receipts, three confirmed, ten exact alert transitions, two open incidents. Simulated 10-second objective: two of four eligible confirmed on time (50%); not production SLA. Concurrent alert deduplication, exact deadline, recovery, role restrictions and restart persistence passed. No native n8n monitoring or outbound alerts; release remains NO-GO.


**Native operational metrics and incident polling:** [Inactive native workflow](examples/runtime-observability-native/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-native-operational-metrics.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52916516199) — 337/337 checks (293 fixture regressions and 44 native checks). Separate authenticated reporting/polling routes, exact PostgreSQL aggregate responses, ten unique persisted transitions, two active incidents, and n8n/PostgreSQL outage/restart recovery. Synthetic ten-second confirmation objective; no automatic schedule, external alerts or production clearance. Release remains NO-GO.


**Durable incident notifications and acknowledgement:** [Private PostgreSQL candidate](examples/runtime-incident-notifications/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-incident-notification-lifecycle.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52917392384) — 337/337 checks (293 fixture regressions and 44 new notification checks), six durable notices, five unique confirmed simulated receipts, one terminal failure, two generation-specific acknowledgements. Atomic queue rollback, concurrent deduplication, lost acknowledgement recovery, escalation boundary and restart persistence passed. Illustrative thresholds; no native notification workflow, live provider or production clearance. Release remains NO-GO.


**Native incident notification lifecycle:** [Inactive native workflow](examples/runtime-incident-notifications-native/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-native-incident-notification-lifecycle.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52917954334) — 396/396 checks (337 fixture regressions and 59 native checks), seven authenticated routes, six durable notices, five exact simulated destination receipts, one terminal failure and two generation-specific acknowledgements. Concurrent claims and acknowledgements, bounded retries, lease fencing, escalation, native/database restart and sanitized history reconciliation passed. No live messaging, scheduling, or production clearance. Release remains NO-GO.


**Durable scheduling and distributed execution:** [Private PostgreSQL candidate](examples/runtime-scheduler/README.md) · [Permanent evidence](docs/evidence/2026-12-31/n8n-durable-scheduler.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52921401100) — 380/380 checks (337 fixture regressions and 43 new checks), 18 accounted due slots: 14 materialized runs, four explicit skips, seven completed with unique simulated effects, two terminal failures and five pending. Concurrent tick/claim, per-schedule lease exclusivity, bounded catch-up, retry fencing and restart persistence passed. Fixed-interval fixture only; native trigger, live scheduling and production acceptance pending. Release remains NO-GO.
