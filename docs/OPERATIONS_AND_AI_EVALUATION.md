# Operations and AI evaluation

Use a dedicated n8n test instance with n8n 2.50.6 and separate provider test destinations. The repository CI pins Node.js 24.22.3. The scoped native CRM rehearsal used disposable Odoo Community 19.0. Keep imported workflows inactive while completing the mappings and acceptance checks.

| System | Import and configuration | Acceptance evidence |
| --- | --- | --- |
| Lead operations | Import project 01. Configure the native API-key Odoo credential with test lead read, create and update permissions. Use an isolated copy for CRM-only verification. | Synthetic case ID, n8n execution, workflow fingerprint, Odoo record and replay result. The model, human approval and outbound receipts require separately approved destinations. |
| Website intelligence | Import projects 14–18 before 19 and set each subworkflow ID. Grant read access to selected GA4 and GSC properties and write access to the test Sheets tabs. Project 24 is a separate workflow. Verify the Asia/Dubai schedule against the target instance. | Run date, site identifier, collector outputs, aggregate result and recorded destination receipt. A successful GA4 read and a matching Sheets row establish separate checks. |
| Approved content publishing | Import projects 10 and 22 separately. Configure read access to the review image, a dedicated review destination, test sheet row and an explicitly approved LinkedIn destination. | Exact text and image reviewed, decision, provider post reference and sheet writeback. For approved provider testing, record which destination was authorized. |

## Recovery and rollback

1. Locate the last execution and capture its workflow revision, input case identifier and provider reference, if available. Review completed provider actions independently before attempting replay.
2. Treat a provider receipt as acceptance. Track confirmed delivery or completion separately when the provider exposes it. A timeout or missing receipt leaves the outcome uncertain. Inspect the destination before retrying. If one of two channels succeeded, reconcile each channel independently.
3. For publishing, compare the approved content against LinkedIn before resubmitting an uncertain post. If the provider post exists and the sheet is stale, update the sheet to the verified receipt during an authorized reconciliation.
4. Export the current revision before a rollback and preserve the failed execution privately. Import the last verified export as an inactive copy. Reapply credential bindings and subworkflow mappings from the matching configuration guide, and run an isolated smoke test.
5. Agree the execution retention period with the workflow owner. Keep production payloads in restricted storage. Preserve only sanitized aggregate reports and checksums in the public repository. Review pinned data, credentials, destination identifiers, template attribution and redistribution rights before sharing a new export.

## Actual model evaluation

The current fixture reports exercise workflow routing using synthetic responses. Actual model quality, latency and cost remain pending. Use an approved test account or a disposable local model endpoint. Submit synthetic inputs to the model stage only and keep CRM writes and outbound actions disconnected during scoring.

Version the workflow export and record the prompt text hash, model name and revision when exposed, response schema, generation settings and provider usage fields. Keep the development and held-out cases in separate sets. Freeze prompts and expected outcomes before using the held-out set.

| Case family | Evaluate |
| --- | --- |
| Clear purchase, rental and investment enquiries | Correct intent, extracted area and budget, prioritization, and a draft grounded in supplied facts. |
| Missing or conflicting details | Explicit unknown fields or a clarifying question, with no invented budget or availability. |
| Unsupported or manipulated requests | Appropriate abstention and no instructions to contact an unapproved destination. |
| English and Arabic samples where bilingual support is claimed | Accurate entity extraction, appropriate reply language and no loss of meaning. |
| Conversation boundaries | Keep unrelated senders and threads separate. Verify earlier context stays attached to the originating conversation. |
| Malformed or incomplete model responses | Rejection before the relevant CRM enrichment or approval stage. |

Record each case ID, expected result, observed result, correction count, latency, token usage and billed or measured cost. Report sample size and all failures. Label unsupported cost metrics as unavailable. Independent assessment requires a separate reviewer.

[Reproducible fixture evidence](evidence/README.md) · [Connected CRM pilot protocol](REAL_ESTATE_LEAD_CASE_STUDY.md#connected-pilot-and-measurement)
