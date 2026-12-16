# WordPress Elementor Subworkflow

Callable n8n workflow for creating a WordPress page and saving its Elementor layout. It creates a draft first, validates the layout receipt against the new page ID, then applies a requested non-draft status.

**Status:** Inactive by default. A native Execute Sub-workflow node and native HTTP nodes were rehearsed against a local WordPress and Elementor stand-in.

## Setup

1. Import [workflow.json](workflow.json) into n8n.
2. Configure a staging WordPress host and application-password credential using [CONFIGURATION.md](CONFIGURATION.md).
3. Confirm the custom Elementor endpoint accepts the documented payload and returns a matching page receipt.
4. In the calling workflow, select this subworkflow, enable waiting for completion, and use **Run once for each item** when processing a list.
5. Start with a draft on staging. Inspect the returned page ID, open the draft in Elementor, and verify the rendered layout before requesting publication.

## Result and failure handling

The caller gets one result containing `ok`, `stage`, `reason`, `page_id`, `slug`, `requested_status`, `page_status`, and `link`. Failure stages are `input`, `connection`, `draft`, `layout`, and `finalize`.

If layout confirmation fails, use the returned page ID to inspect the draft before retrying. A final status timeout or unexpected response leaves the final status unconfirmed. Check the existing page by ID before retrying. If draft creation times out without returning an ID, look up the intended slug on staging before sending a new request.

## Validation

The corrected workflow passed **12 of 12** local scenarios in n8n 2.50.6. The original passed **3 of 12** on the same behavior checks. Tests covered ordering, one layout per page, invalid input, authentication failure, missing IDs, layout errors, and final status confirmation.

![Twelve isolated n8n execution results for the WordPress Elementor Subworkflow](../../docs/images/execution-evidence/wordpress-elementor-subworkflow.png)

[Execution evidence](../../docs/evidence/2026-12-15/wordpress-elementor-subworkflow.json) · [Structural validation](validation.json). The custom plugin, live WordPress permissions, Elementor rendering, and live publication remain outside verification.

## Source

Prepared from the owner-supplied export `WordPress Elementor Builder.json`. The disconnected page lookup is retained as a staging diagnostic.
