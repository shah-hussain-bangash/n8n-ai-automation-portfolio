# Social Media Post Automation

Scheduled Google Sheets content selection, Anthropic post generation, Telegram review, Google Drive media retrieval, LinkedIn publishing and draft Facebook/Instagram media branches.

**Status:** Inactive workflow export. An earlier revision of the approval-gated LinkedIn branch passed eight local n8n scenarios using synthetic posts and simulated providers. [Execution evidence](../../docs/evidence/2026-12-15/social-media-post-automation.json).

## Architecture

Entry points: `Schedule Trigger`, `Schedule Trigger1`, `Telegram Trigger`

Integrations: Google Sheets, Anthropic, Telegram, Google Drive, LinkedIn, Facebook / Instagram Graph API.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Resolve the review items below, then manually test success, rejection, missing-data and provider-failure paths. Inspect delivery/audit results before activation.

## Reviewed image and recovery

The LinkedIn route reuses the same n8n binary item sent to Telegram for review. It does not fetch the Drive file again after approval. Immediately before publication, the workflow reads the stored image bytes. If the preview attachment is unavailable or empty, the workflow stops before LinkedIn and requires a fresh approval. Preserve n8n binary data for the review period.

Run `node --test scripts/check_linkedin_reviewed_media.mjs` from the repository root. The check exercises the exported Code node, inline and storage-backed data, missing data, and the approval-to-publisher connections. It runs in Node with fixture data. [Reviewed-media execution report](../../docs/evidence/2026-12-16/linkedin-reviewed-media.json). Run `python3 scripts/rehearse_linkedin_media_restart.py` with n8n 2.50.6 and `psql` on `PATH`, and a [disposable PostgreSQL fixture](CONFIGURATION.md#publication-claims) to exercise restart recovery. It starts a disposable n8n server, waits for nine individual executions and two competing approvals, restarts it and submits synthetic decisions using the original callback URLs. The report compares reviewed and published image hashes and verifies denial, missing media, valid post references and uncertain publication. The [earlier archived restart report](../../docs/evidence/2026-12-16/linkedin-media-restart.json) records that both cases resumed and the approved image hashes matched. The [connected acceptance plan](CONNECTED_ACCEPTANCE.md) covers live Telegram review and LinkedIn delivery. The earlier eight native n8n fixture scenarios apply to the earlier export recorded in the evidence report.

The LinkedIn path writes **Posted** only for a numeric `urn:li:share` or `urn:li:ugcPost` receipt. A missing or unrelated reference, or an error from the LinkedIn publishing node, updates only the source row’s status to **Reconciliation Required**. The workflow then raises an error. Scheduled intake selects **Pending** rows, so the held row requires manual reconciliation. Check provider history and record a confirmed post, or return the row to **Pending** after confirming no post exists. Before calling LinkedIn, the workflow sets the row to **Publishing** and confirms the acknowledgment matches the source row. If that write fails, the publisher is skipped. If the final **Posted** update fails, the row remains **Publishing**, outside the scheduled set. Recover the post reference from execution data and reconcile against LinkedIn before resetting a held row. Before setting **Publishing**, an atomic PostgreSQL claim reserves the source row for its configured queue. Competing executions stop before any provider call. An interrupted or successful execution leaves its claim in place for safe reconciliation. [LinkedIn Posts API reference](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api#post-creation-response).

## Review before activation

- Several Facebook/Instagram Graph API nodes contain only empty options. These are unfinished publishing steps; configure destinations, operations and media payloads before use.
- Review both scheduled entry paths and the Telegram trigger to confirm approval, selected content and media remain correlated.
- Configure LinkedIn profile, Telegram chat, Drive resources, sheet columns and all required service credentials.
- Validate image/video binary mappings, publishing status polling and post-success sheet updates using test destinations.
- Test duplicate-run behavior with connected test destinations before enabling scheduled publication. When LinkedIn returns no post reference, check whether it created a post before retrying.

## Validation

45 nodes and 43 connections inspected. JSON parsing, unique node names/IDs and connection targets checked. See [validation.json](validation.json). The local run covered pending-row selection, final AI text extraction, approval handling, simulated publish results, and the sheet status mapping. Connected providers and the draft Facebook and Instagram branches remain to be tested.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| Schedule Trigger | `n8n-nodes-base.scheduleTrigger` | default |
| Get row(s) in sheet | `n8n-nodes-base.googleSheets` | default |
| Filter | `n8n-nodes-base.filter` | default |
| Limit | `n8n-nodes-base.limit` | default |
| Create a post | `n8n-nodes-base.linkedIn` | default |
| Update row in sheet | `n8n-nodes-base.googleSheets` | update |
| Prepare Post Data | `n8n-nodes-base.set` | default |
| Image or Video | `n8n-nodes-base.switch` | default |
| Download Image | `n8n-nodes-base.googleDrive` | download |
| Facebook Graph API | `n8n-nodes-base.facebookGraphApi` | default |
| Instagram - Create Media | `n8n-nodes-base.facebookGraphApi` | default |
| Instagram - Publish Media | `n8n-nodes-base.facebookGraphApi` | default |
| Download Video | `n8n-nodes-base.googleDrive` | download |
| Instagram - Create Reel | `n8n-nodes-base.facebookGraphApi` | default |
| Wait | `n8n-nodes-base.wait` | default |
| Instagram - Check Reel | `n8n-nodes-base.facebookGraphApi` | default |
| If1 | `n8n-nodes-base.if` | default |
| Instagram - Publish Reel | `n8n-nodes-base.facebookGraphApi` | default |
| Facebook - Start Reel | `n8n-nodes-base.facebookGraphApi` | default |
| Facebook - Upload Reel | `n8n-nodes-base.facebookGraphApi` | default |
| Facebook - Publish Reel | `n8n-nodes-base.facebookGraphApi` | default |
| If | `n8n-nodes-base.if` | default |
| Message a model | `@n8n/n8n-nodes-langchain.anthropic` | default |
| Send message and wait for response | `n8n-nodes-base.telegram` | sendAndWait |
| Prepare LinkedIn Post | `n8n-nodes-base.code` | default |
| Send a photo message | `n8n-nodes-base.telegram` | sendPhoto |
| Search files and folders | `n8n-nodes-base.googleDrive` | default |
| Download file | `n8n-nodes-base.googleDrive` | download |
| Use Reviewed Image | `n8n-nodes-base.code` | default |
| Verify Reviewed Image Bytes | `n8n-nodes-base.code` | default |
| Acquire LinkedIn publication claim | `n8n-nodes-base.postgres` | executeQuery |
| LinkedIn publication claim acquired? | `n8n-nodes-base.if` | default |
| LinkedIn publication claim unavailable | `n8n-nodes-base.stopAndError` | default |
| Mark row Publishing | `n8n-nodes-base.googleSheets` | update |
| Restore reviewed image for LinkedIn | `n8n-nodes-base.code` | default |
| Schedule Trigger1 | `n8n-nodes-base.scheduleTrigger` | default |
| Get row(s) in sheet1 | `n8n-nodes-base.googleSheets` | default |
| Filter1 | `n8n-nodes-base.filter` | default |
| Limit1 | `n8n-nodes-base.limit` | default |
| Create a post1 | `n8n-nodes-base.linkedIn` | default |
| LinkedIn post receipt valid? | `n8n-nodes-base.if` | default |
| Hold row for LinkedIn reconciliation | `n8n-nodes-base.googleSheets` | update |
| LinkedIn receipt missing | `n8n-nodes-base.stopAndError` | default |
| Update row in sheet1 | `n8n-nodes-base.googleSheets` | update |
| Telegram Trigger | `n8n-nodes-base.telegramTrigger` | default |

## Source

Prepared from the owner-supplied export `Social Media Post Automation.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. No independently verified production performance metrics are claimed. User-supplied visual references are identified below.

## Visual references

These owner-supplied visuals are documentation references. Historical canvases may differ from the current export. Diagrams and dashboard concepts are not runtime validation or evidence that all depicted features are implemented.

**Approval-based social publishing — Design reference.** Conceptual generate-review-publish flow; verify rejection and regeneration behavior in the actual workflow.

![Approval-based social publishing](../../docs/images/social-designs/approval-based-social-publishing.png)

Related visuals:

- [Social publishing text flow](../../docs/images/social-designs/social-publishing-text-flow.png) — Design reference. Text diagram of proposed approval and rejection paths.
- [Multi-platform social publishing architecture](../../docs/images/social-designs/multi-platform-social-design.png) — Design reference. Proposed multi-site and multi-platform scope, not evidence that every platform is implemented or tested.

[Browse all 35 images](../../docs/GALLERY.md).
