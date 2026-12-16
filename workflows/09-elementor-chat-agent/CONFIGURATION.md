# Configuration

| Item | Setup |
| --- | --- |
| Anthropic Chat Model | Attach the Anthropic credential and replace `REPLACE_WITH_MODEL_1` with an image-capable model enabled for the account. |
| Create Elementor Draft | Replace `REPLACE_WITH_ELEMENTOR_BUILDER_WORKFLOW_ID` by selecting the imported Project 08 staging builder. Publish it in staging so n8n can execute it. Ensure it accepts `page_title`, `page_slug`, `page_status`, and `elementor_data`. |
| Staging WordPress | Configure the host, WordPress credentials, and Elementor save endpoint in [Project 08](../08-wordpress-elementor-subworkflow/CONFIGURATION.md). |
| Chat access | The trigger is private in the export. Use the editor chat for review. Configure authentication and authorized user access if exposing the chat to operators outside the editor. |

Send one brief of up to 6,000 characters and optionally one PNG, JPEG, WebP or GIF screenshot. Plain requests return a design plan. An explicit `draft:` prefix permits a new draft.

The wrapper accepts a builder receipt only when it confirms `ok: true`, stage `complete`, a numeric positive `page_id`, and `page_status: draft`. For missing or incompatible receipts, check the staging builder execution and any page ID returned before retrying.
