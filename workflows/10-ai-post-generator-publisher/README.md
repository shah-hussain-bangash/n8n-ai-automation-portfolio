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

## Supplemental transactional publication safety reference

[Reference implementation and test scope](publisher-safety/README.md). The prototype exercises atomic SQLite reservation and dispatch claim, exact content-bound approval, duplicate payload rejection, uncertain outcome recovery and independent simulated delivery readback. It is separate from the n8n workflow; no live posting or integration is performed. The production Google Sheets concurrency limitation remains.

[21/21 verified local and hosted reference cases](../../docs/evidence/2026-12-29/publisher-safety-reference.json) · [Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52517658202). Matching implementation fingerprints and results show the local transaction protections and simulated delivery readback; no real provider integration or posts. This evidence is separate from the previously recorded 12 native workflow cases.

### Source control follow-up

[Read-only source review](../../docs/evidence/2026-12-29/publisher-source-control-review.json) confirms the exact unpublished source title, daily 4 PM Dubai schedule configuration, approval response and displayed true comparison. The post-create node is terminal; the separate HTTP branch does not depend on its receipt. The visible attempt counter does not establish atomic content reservation. Require trusted revision-bound approval, duplicate protection and independent provider readback before an authorized connected release. No real posts or production changes; public inactive export unchanged.
