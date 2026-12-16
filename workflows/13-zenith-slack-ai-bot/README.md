# Zenith Slack AI Bot

Answers questions about Slack navigation, threads, and collaboration. A human app mention starts or continues a conversation in its original thread. The bot can explain how to find workspace files or change settings through Slack's interface.

**Status:** Inactive by default. The native Gemini agent, conversation memory and outbound HTTP nodes were rehearsed with local Gemini and Slack simulations.

## Setup

1. Import [workflow.json](workflow.json) and connect a Slack test workspace using [CONFIGURATION.md](CONFIGURATION.md).
2. Attach the Gemini credential in the chat model node.
3. Verify root mentions, follow-up mentions, and a separate thread in a private test channel before activating the workflow.

## Routing and memory

- The normalizer accepts human `app_mention` events, removes leading mention tags, and skips bot events, invalid thread IDs, and empty questions. Repeated copies of the same event within one input batch are collapsed.
- Replies use the originating channel and the parent message timestamp. The memory key combines the workspace when it is available, channel and parent timestamp, so a follow-up can reuse history in that thread.
- The workflow escapes Slack mention markup in model replies and turns off link previews and channel broadcasts. If Gemini fails, it returns a brief fallback. If Slack does not confirm the reply, the execution records an unconfirmed result for review.
- Conversations in each thread can share context across participants. Keep the Simple Memory deployment consistent across executions, and use shared storage if deploying across multiple workers.

## Validation

The corrected workflow passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **0 of 12** on the same checks. Cases covered root and nested mentions, memory reuse and isolation, invalid events, duplicate events in a batch, model failure, escaped mentions, and negative Slack receipts.

![Twelve isolated execution results for the Zenith Slack AI Bot](../../docs/images/execution-evidence/zenith-slack-ai-bot.png)

[Execution evidence](../../docs/evidence/2026-12-15/zenith-slack-ai-bot.json) · [Structural validation](validation.json). Live Slack event delivery, Google Gemini credentials, and production message posting remain unverified.

## Source

Prepared from the owner-supplied export `Zenith AI Bot.json`. The workspace help prompt is retained in scope, with no connected workspace search tool.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Slack event plus thread context |
| Control | Workspace access required |
| Expected output | Thread reply and provider result |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Send a message in a test Slack thread. Verify the reply points to the originating thread and compare a similar request in a different conversation.
3. Replay the event and try a non-user message. Inspect any previously accepted Slack reply before retrying a timed-out submission.

### Evidence and reproduction

- The archived run covers threading and memory behavior with synthetic events. Connected Slack authorization and real Gemini response quality remain open. [12/12 cases](../../docs/evidence/2026-12-15/zenith-slack-ai-bot.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
