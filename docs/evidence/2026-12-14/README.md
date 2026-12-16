# Execution evidence for December 14, 2026

## GitHub Actions run #7

[Open the successful run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49292035537). The job ran n8n 2.50.6 and passed 20 scenarios across six portfolio workflows. The JSON files below are the original files from the run artifact.

| Recorded output | Cases | What ran |
| --- | --- | --- |
| [Lead intake](lead-intake.json) | 3 | Required-field validation with a simulated CRM boundary |
| [Lead approval and delivery](lead-approval.json) | 4 | CRM create/update, simulated approval decisions, and delivery routing |
| [Website uptime](uptime.json) | 3 | HTTP 200, HTTP 503, and missing-domain handling |
| [Analytics collectors](collectors.json) | 10 | GA4, Search Console, PageSpeed, and keyword ranking with simulated providers and Sheets |

## EspoCRM lead management

[Read the local test evidence](espocrm-lead-management.json). Three of four scenarios passed against the uploaded export. The quotation-mark case failed before the CRM create request because the JSON body was invalid. A local correction passed all four scenarios using the same test inputs and a simulated CRM. The correction was exercised locally. Live EspoCRM, approval, and message delivery were outside this test.

The updated GitHub export subsequently passed five local scenarios, including quotation marks on both create and update. [Read the updated export results](espocrm-export-regression.json).
