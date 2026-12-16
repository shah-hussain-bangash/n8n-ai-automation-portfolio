# Real estate lead automation case study

A property enquiry can arrive twice, and a draft can reach an approval step without receiving a valid approval. This n8n workflow checks Odoo for an existing lead, drafts a follow-up, and routes delivery only after an explicit approval.

[Workflow and setup](../workflows/01-ai-real-estate-lead-management/README.md) · [Recorded approval JSON](../workflows/01-ai-real-estate-lead-management/approval-execution.json) · [Portfolio verification](evidence/2026-12-15/portfolio-verification.json)

## Two-minute walkthrough

[Watch the evidence walkthrough (MP4)](case-study-assets/n8n_CRM_Evidence_Walkthrough.mp4). It presents the archived simulated execution results.

| Time | What to show | What to verify |
| --- | --- | --- |
| 0:00–0:25 | Open the [workflow export](../workflows/01-ai-real-estate-lead-management/workflow.json) and show the validation, Odoo lookup and approval decisions. | Missing required fields stop before CRM lookup. |
| 0:25–0:55 | Open `new-approved` in the [execution JSON](../workflows/01-ai-real-estate-lead-management/approval-execution.json). | One create request, followed by approval, one email request, one WhatsApp request and a contacted-status update. |
| 0:55–1:25 | Compare `replay-denied` with `replay-string-approval`. | The two replays use the existing CRM record. Both reach review without sending. The string `"true"` does not count as approval. |
| 1:25–2:00 | Open the [rehearsal implementation](../scripts/rehearse_lead_approval.py) and the [hosted rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49518560435). | n8n executes the selected workflow nodes, with loopback services checking the CRM field mappings and routing. |

## Recorded results

| Scenario | CRM creates | CRM updates to existing lead | Email requests | WhatsApp requests | Review requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| `new-approved` | 1 | 0 | 1 | 1 | 0 |
| `replay-denied` | 0 | 1 | 0 | 0 | 1 |
| `replay-string-approval` | 0 | 1 | 0 | 0 | 1 |
| `missing-email` | 0 | 0 | 0 | 0 | 0 |

The update column counts duplicate-handling updates. Classification and contacted-status writes are recorded separately in the JSON. The fixture rejected mismatched record IDs, used synthetic enquiries and simulated provider responses. The [December 15 report](evidence/2026-12-15/portfolio-verification.json) ties the four approval and three intake results to the same workflow SHA-256.

![Previously recorded portfolio verification results](images/execution-evidence/portfolio-verification.png)

### Reproduce

With n8n `2.50.6` available on `PATH`, run the existing scripts from the repository root.

```bash
python3 scripts/rehearse_lead_intake.py
python3 scripts/rehearse_lead_approval.py
```

## Connected pilot and measurement

Configure a dedicated Odoo test workspace using the [project configuration](../workflows/01-ai-real-estate-lead-management/CONFIGURATION.md). Use a separate inactive workflow copy and end the test path after the CRM create or update. Submit a new synthetic enquiry, replay it, and submit one with a missing required field. Capture the n8n execution and the Odoo result. Check that the new enquiry creates one record, the replay keeps the same Odoo record ID and the incomplete enquiry produces no CRM write. The approval and delivery paths remain covered by the isolated rehearsal.

Post JSON to the Webhook node's **Test URL** while n8n is listening for a test event. Start with a unique email in the sandbox. Reuse that exact email for the replay.

```json
{
  "name": "Synthetic Dubai Enquiry",
  "email": "crm-pilot-001@example.invalid",
  "phone": "",
  "message": "Test enquiry about a two-bedroom apartment in Dubai."
}
```

| Run | Input change | Expected sandbox result |
| --- | --- | --- |
| Create | Submit the payload above. | One opportunity has the matching email and enquiry description. Capture its Odoo ID. |
| Replay | Keep the name and email, and change `message` to `Synthetic replay for the same enquiry.` | The existing ID receives the updated description. There is still one matching opportunity. |
| Reject | Omit `email`. | The validation branch rejects the payload before the Odoo lookup. |

Compare manual and automated handling of the same synthetic cases. Use separate test datasets so neither path inherits records from the other. Record hands-on time and elapsed time separately. Report the sample size and median time for each path. Record manual actions, duplicate records and rejected incomplete enquiries as counts. Time savings and live provider outcomes require an observed connected pilot.

### Pilot design

Use one designated sales operations participant and one workflow owner. Record both roles, the sandbox owner, the tested workflow fingerprint, n8n and Odoo versions, and the evaluation start and end dates before running. Use only synthetic enquiries in a disposable CRM. Keep the workflow copy inactive and its path ending at the CRM write.

Use a single scheduled 60-minute test session. Prepare four synthetic leads. For each lead, compare a create, a replay with a changed description, and an incomplete submission across the manual and automated paths, using separate datasets. Alternate which path runs first. The manual baseline is the participant checking for the email in Odoo and applying the same create, update or reject rules by hand. Record any intervention required to complete the automated path.

| Measure | Record for each case |
| --- | --- |
| Correlation | Case ID, path, workflow fingerprint, n8n execution reference for automated cases, and sanitized CRM record reference. |
| Completion | Expected branch ran, the matching CRM count was correct, and the description matched the input. Rejection is complete when there is no CRM write. |
| Errors | Count incorrect branches, duplicate records, incorrect fields and cases requiring manual correction. |
| Time | Record elapsed seconds from input to verified outcome and active operator seconds, including corrections. |
| Cost | Record incremental n8n and Odoo test costs and any metered usage. Model and messaging calls are outside this CRM-only pilot. |

Report the actual case count per path, completion and error counts, median elapsed and hands-on time, correction minutes, and incremental cost. Preserve the case log and one sanitized create/replay pair before the sandbox is reset. The workflow owner should stop the session if a case writes to the wrong destination or produces a duplicate. Preserve the failed execution for review, restore the disposable sandbox from its pre-test snapshot or reset it, and rerun the case on the last verified workflow revision.

Pilot status is pending a named participant, sandbox access and a scheduled test session.

## SEO monitoring recovery verification

The [multi-site traffic workflow](../workflows/24-multi-site-traffic-monitoring/README.md) has [isolated evidence](evidence/2026-12-15/multi-site-traffic-monitoring.json) for 20 checks and a 320-row synthetic association test. For a connected recovery check, verify GA4 property access first. Then use one authorized test property and a dedicated Google Sheets destination in an inactive workflow copy with notifications disabled. Compare the GA4 result in the n8n execution with the rows written by the same run.
