# Configuration

| Integration | Setup |
| --- | --- |
| WhatsApp Trigger | Attach the Meta application credential and use a test business number. |
| Normalize Incoming Text and Send message | Replace `REPLACE_WITH_PHONENUMBERID_1` in both nodes with the same WhatsApp Business phone number ID. The normalizer checks inbound metadata against this ID. |
| Google Gemini Chat Model | Attach the Gemini credential and select the model for the FAQ and inventory agent. |
| Google Sheets | Replace `REPLACE_WITH_SPREADSHEET_ID` and the three tab ID placeholders. Attach Sheets credentials to the reads and the separate order writer. |

| Tab | Required headers |
| --- | --- |
| `REPLACE_WITH_INVENTORY_TAB_ID` | `sku`, `available_quantity`. Use unique uppercase SKU values and nonnegative whole-number quantities. |
| `REPLACE_WITH_FAQ_TAB_ID` | `question`, `answer`. Keep this a small, public-facing reference tab. |
| `REPLACE_WITH_ORDERS_TAB_ID` | `message_id`, `sender`, `sku`, `quantity`, `status`. Keep IDs and sender numbers as plain text. |

The order command accepts whole quantities from 1 to 100. A confirmed write records `pending_review`. Restrict access to the orders tab because it stores customer phone numbers. The agent tools read the public-facing inventory and FAQ tabs.

[Google Sheets row operations](https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets/sheet-operations/)
