# WhatsApp Customer Service Agent

Routes inbound WhatsApp text to a Gemini agent for FAQ and stock questions. Explicit order commands follow a separate Google Sheets path for inventory verification and request logging.

**Status:** Inactive by default. Native n8n routing was tested with synthetic webhook events and simulated agent, Google Sheets and WhatsApp responses.

## Setup

1. Import [workflow.json](workflow.json) and configure an isolated WhatsApp Business number and test spreadsheet using [CONFIGURATION.md](CONFIGURATION.md).
2. Select a Gemini model and connect the read-only FAQ and inventory tabs. Keep the orders data outside the agent's tools.
3. Rehearse a normal enquiry and an order request from test numbers before activating the workflow. Confirm message routing, session isolation, and the resulting orders sheet row.
4. Serialize order writes for this sheet. The workflow checks the WhatsApp message ID and uses it as the row key. Google Sheets provides an upsert, and simultaneous deliveries still need operational serialization.

## Customer interactions

| Input | Behavior |
| --- | --- |
| Normal text enquiry | Route to the FAQ and inventory assistant. Use a conversation key scoped to the business number and sender. |
| `ORDER SKU-1 2` | Validate the SKU and quantity, check stock, and record `pending_review` if the sheet write is confirmed. |
| Delivery status, media-only message, malformed event, or another business number | Skip the event before contacting the agent or Sheets. |
| A replay of an already recorded order message | Skip the new write and acknowledgement. |

An order acknowledgement confirms a request for review. Fulfillment, stock reservations, and payments are handled separately.

## Validation

The corrected workflow passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **1 of 12** on the same checks. Cases included multiple senders, wrong business number, delivery status, media, malformed input, duplicate and replayed order messages, stock shortage, and a failed order write.

![Twelve isolated execution results for the WhatsApp Customer Service Agent](../../docs/images/execution-evidence/whatsapp-customer-service-agent.png)

[Execution evidence](../../docs/evidence/2026-12-15/whatsapp-customer-service-agent.json) · [Structural validation](validation.json). Live webhook registration, Gemini tool calls, Sheets writes, and WhatsApp delivery remain unverified.

## Source

Prepared from the owner-supplied export `Whatsapp API Integration.json`. The FAQ and inventory tools are now read-only. The order writer moved to an explicit branch outside the agent.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Inbound WhatsApp message |
| Control | Explicit order request before order write |
| Expected output | Reply or order record |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Send a synthetic WhatsApp message from each of two test numbers. Verify the sender context and check that an order record appears only after an explicit request.
3. Try an unrelated sender or a repeated order request. Check which response or write occurred before replaying an uncertain request.

### Evidence and reproduction

- Use the archived sender, order and replay cases as a baseline. Connected context isolation, consent and durable duplicate protection need verification. [12/12 cases](../../docs/evidence/2026-12-15/whatsapp-customer-service-agent.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
