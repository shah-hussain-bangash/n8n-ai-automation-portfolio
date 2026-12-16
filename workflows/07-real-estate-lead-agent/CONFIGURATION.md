# Configuration

| Integration | Setup |
| --- | --- |
| Odoo | Attach the same Odoo credential to the lookup, create, and update nodes. Confirm it can search, create, and write `crm.lead` opportunities in the intended database. Resolve duplicate email matches before relying on automatic routing. |
| OpenAI | Attach the model credentials and replace `REPLACE_WITH_MODEL_1` in both model nodes. |
| Slack | Select the summary, approval, and manual review destinations in place of `REPLACE_WITH_CHANNELID_1`, `REPLACE_WITH_CHANNELID_2`, and `REPLACE_WITH_CHANNELID_3`. |
| Brevo | Attach the Brevo credential and replace `REPLACE_WITH_EMAIL_1@example.com` with a verified sender. |
| WhatsApp | Attach the WhatsApp API credential and replace `REPLACE_WITH_WHATSAPP_MESSAGES_URL` with the approved account's messages endpoint. Verify eligibility for text replies before running a connected test. |
| Power BI | The reference node is disconnected and disabled. Configure the destination and payload before reconnecting it. |

## Webhook fields

Pass a JSON object with `name` and `email`. Optional context fields are `phone`, `whatsappOptIn`, `source`, `budget`, and `message`. WhatsApp also needs a valid international phone number and a boolean opt-in of `true`. The workflow uses the ID returned by Odoo for CRM writes. The response status records whether each provider accepted the submission. Verify recipient delivery through provider delivery events.
