# Workflow catalog reconciliation

Reviewed 15 December 2026. The 24 repository exports were inspected as JSON, not just by directory title. Their internal workflow names were compared with the visible first page of the source workspace. Name equality is a candidate identity match, not proof of matching revisions.

## Existing exports

| Catalog ID | Export workflow name | Nodes | First-page name match |
| --- | --- | ---: | --- |
| 01 | Real Estate Lead Management (AI) | 37 | Yes |
| 02 | Final Lead Management Automation With Power BI | 50 | Yes |
| 03 | Email Reply Automation (Outlook + Google Sheets) | 27 | Not visible |
| 04 | Send WhatsApp bulk template messages from Google Sheets or CSV via WOZTELL | 24 | Yes |
| 05 | Generate videos automatically with Veo3 Fast API, Google Drive & email notifications | 29 | Not visible |
| 06 | Complete Lead Management Automation (Google Sheets CRM) | 48 | Yes |
| 07 | Real Estate Lead Automation | 28 | Yes |
| 08 | WordPress Elementor Builder | 12 | Yes |
| 09 | Elementor Website Builder | 11 | Yes |
| 10 | Post Generator & Publisher (Test - LLG) | 25 | Yes |
| 11 | Whatsapp API Integration | 22 | Yes |
| 12 | Real Estate Lead Pipeline → Odoo CRM | 23 | Yes |
| 13 | Zenith AI Bot | 9 | Yes |
| 14 | WF-02 GA4 Daily Collector | 7 | Yes |
| 15 | WF-04 GSC Daily Collector | 9 | Yes |
| 16 | WF-06 Uptime Monitor | 8 | Yes |
| 17 | WF-07 PageSpeed Monitor | 9 | Yes |
| 18 | WF-08 Keyword Ranking | 9 | Yes |
| 19 | WF-01 Master Traffic Orchestrator | 15 | Yes |
| 20 | EspoCRM Lead Managament Automation Complete | 34 | Yes |
| 21 | Customer Email Reply Management - EspoCRM | 50 | Yes |
| 22 | Social Media Post Automation | 38 | Yes |
| 23 | AI Outbound Call Agent (ElevenLabs + Twilio) | 11 | Yes |
| 24 | SEO Monitoring Pipeline (GSC → Sheets → Slack) | 85 | Yes |

## Second-page review

The two exports absent from page one appeared on page two. The 24 exported names therefore all had candidate matches in the two inspected inventory pages. The Social Media Post Automation cloud editor still displayed an image download after the approval step. The corresponding repository correction is tracked in [PR #2](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/pull/2).

Cloud identifiers, exact deployed revisions, publication status per revision and outstanding dependencies require authorized source snapshots to reconcile. Additional workflows remain unclassified until their definitions and references are reviewed. [Repository capability matrix](WORKFLOW_CAPABILITY_MATRIX.md)

## Acceptance checklist for each addition

- Obtain authorized source JSON and reconcile identity/revision against existing exports.
- Check dependencies, template attribution and permission to publish.
- Strip credentials, webhook secrets, personal data and internal account references; keep the export inactive.
- Add project README, setup guide, validation results and reproducible synthetic fixtures.
- Exercise success, failure, duplicate and approval paths as relevant; do not contact live recipients.
- Capture genuine execution output and label simulated integrations; link evidence from the project and portfolio index.

The inventory review used read-only navigation. No cloud export was changed or executed.
