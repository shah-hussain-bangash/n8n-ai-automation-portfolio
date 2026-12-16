# Elementor Chat Agent

Turn a brief or screenshot into an Elementor design plan. An explicit `draft:` request sends editable containers, headings and text to the configured [WordPress Elementor builder](../08-wordpress-elementor-subworkflow/README.md).

**Status:** Inactive by default. The chat is available through the n8n editor. Native Anthropic and subworkflow nodes were exercised against local test endpoints.

## Setup

1. Import this workflow and the linked builder into the same n8n project.
2. In the Anthropic Chat Model node, attach credentials and choose an image-capable model. See [configuration](CONFIGURATION.md).
3. In **Create Elementor Draft**, select the imported staging builder workflow. Publish that builder in staging so the local chat can call it.
4. Use the editor chat to send a brief or a single screenshot. Begin with a planning request, then test a `draft:` request and inspect the staged page by ID.

## Chat requests

| Request | Result |
| --- | --- |
| `Describe this landing page` with an optional screenshot | A design plan and notes on missing assets |
| `draft: Create an editable brochure draft` | A staging draft ID after the builder confirms the draft |
| Blank message with no image, unsupported file, or several images | Input feedback before calling the model |

The initial Elementor draft uses native containers, headings and text widgets. Add the design's imagery, forms, navigation, custom styling, and responsive refinements in Elementor using the plan. The builder receives a fixed `draft` status and the chat accepts no existing page ID for edits. If the builder returns an ID with an uncertain result, review the existing page before retrying.

## Validation

The corrected workflow passed **12 of 12** local scenarios in n8n 2.50.6. The original passed **3 of 12**. The tests checked image bytes sent to the model, separation of planning and draft creation, validation of model output, preservation of the draft status, and handling of an unconfirmed builder response.

![Twelve execution results for Elementor Chat Agent](../../docs/images/execution-evidence/elementor-chat-agent.png)

[Execution evidence](../../docs/evidence/2026-12-15/elementor-chat-agent.json) · [Structural validation](validation.json). Local tests used synthetic chat inputs and simulated model and builder responses. Browser uploads, live Anthropic responses, actual WordPress writes, and Elementor rendering remain unverified.

## Source

Prepared from the owner-supplied export `Elementor Website Builder.json`. The model-driven workflow tool was replaced with an explicit, draft-only subworkflow call.
