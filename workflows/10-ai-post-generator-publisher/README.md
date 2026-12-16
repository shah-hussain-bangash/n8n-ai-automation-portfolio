# AI Post Generator and Publisher

Schedule a board-game topic review from Google Sheets. Gemini drafts the copy. The workflow selects an Unsplash image and sends the post and image link to Telegram for approval. A confirmed approval leads to asset download, a LinkedIn image post, and a Google Sheets status update.

**Status:** Inactive by default. Native n8n branching and HTTP nodes were rehearsed with a local image API, simulated Google Sheets, Gemini, Telegram and LinkedIn.

## Setup

1. Import [workflow.json](workflow.json) into n8n. Configure the credentials and sheet columns in [CONFIGURATION.md](CONFIGURATION.md).
2. Run a connected rehearsal in isolated test accounts. Check the Telegram review message against the rendered LinkedIn text and attachment.
3. Confirm the LinkedIn organization and n8n workflow time zone before activation. Keep this schedule serialized so publishing runs cannot simultaneously claim the same row.

## Approval and status

- The workflow considers up to three distinct unused topics per run. Rejection moves to the next topic. Boolean `true` is required for the approval path.
- A photo requires an Unsplash credit and a recorded download event. The approved image is passed to LinkedIn in the binary `data` field.
- The sheet row moves to `publishing` before the LinkedIn request. A valid post URN is written alongside `used` after acceptance.
- If LinkedIn or the final sheet update cannot be confirmed, review the existing LinkedIn destination before manually resolving the row. A row left in `publishing` is excluded from future runs. This status is a rerun guard, and serialized runs are required because Google Sheets updates do not provide an atomic claim.

## Validation

The corrected workflow passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **0 of 12** under the same checks. Cases included no topics, rejection and a second approval, the three-topic limit, text in place of boolean approval, invalid model output, missing or invalid image data, reservation failure, missing LinkedIn receipt, and failed sheet writeback.

![Twelve isolated execution results for the AI Post Generator and Publisher](../../docs/images/execution-evidence/ai-post-generator-and-publisher.png)

[Execution evidence](../../docs/evidence/2026-12-15/ai-post-generator-and-publisher.json) · [Structural validation](validation.json). Production schedule timing, LinkedIn delivery, credentials and live Sheets writes remain unverified.

## Source

Prepared from the owner-supplied export `Post Generator & Publisher (Test - LLG).json`. It retains the board-game editorial prompt and uses the LinkedIn node for image upload and post creation.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Schedule and topic rows |
| Control | Approve text and image |
| Expected output | Post reference and topic status |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Use a test topic and media source. Review the proposed text and image, approve through the review path and confirm that the returned LinkedIn post reference matches the topic marked used.
3. Reject an item and exercise the bounded replacement path. If a post reference is missing, inspect LinkedIn and the topic state before attempting publication again.

### Evidence and reproduction

- The archived suite confirms isolated approval and receipt routing. Concurrent reservation and recovery after an uncertain remote post remain open. [12/12 cases](../../docs/evidence/2026-12-15/ai-post-generator-and-publisher.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
