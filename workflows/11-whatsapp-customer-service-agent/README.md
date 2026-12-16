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

## Reproduce message routing and order receipts

Before acknowledging an order request, the workflow verifies that the Sheets response contains one row with the same message ID, sender, SKU, quantity and pending status. If the response is ambiguous or does not match, the workflow asks the customer to check with the team.

With n8n 2.50.6 and Python 3 installed, run this command from the repository root.

```bash
python3 scripts/rehearse_whatsapp_order_receipts.py
```

The rehearsal uses n8n's native flow and Code nodes with synthetic WhatsApp events and stand-ins for Gemini, Sheets and WhatsApp delivery. It checks the keys passed to the FAQ branch, replay suppression and which acknowledgements reach the send boundary. Concurrent Sheets writes, provider delivery and live Gemini memory behavior remain separate connected checks.

Eight cases passed on n8n 2.50.6 at commit `56ffc5e3d1c6c632997c81bec31f1cd8674db36e`. The exact JSON was copied from the Actions artifact after verifying its SHA-256 checksum. [Execution report](../../docs/evidence/2026-12-16/whatsapp-order-receipts-native.json) · [GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/49735285443)

## Validation

The December 15 revision passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **1 of 12** on the same checks. Cases included multiple senders, wrong business number, delivery status, media, malformed input, duplicate and replayed order messages, stock shortage, and a failed order write.

![Twelve isolated execution results for the WhatsApp Customer Service Agent](../../docs/images/execution-evidence/whatsapp-customer-service-agent.png)

[Execution evidence](../../docs/evidence/2026-12-15/whatsapp-customer-service-agent.json) · [Structural validation](validation.json). Live webhook registration, Gemini tool calls, Sheets writes, and WhatsApp delivery remain unverified.

## Source

Prepared from the owner-supplied export `Whatsapp API Integration.json`. The FAQ and inventory tools are now read-only. The order writer moved to an explicit branch outside the agent.
