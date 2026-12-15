# Configuration

| Integration | Setup |
| --- | --- |
| Facebook Lead Ads | Select the staging page and form. Provide the Facebook lead ID and at least one valid email or international phone number. |
| Odoo | Attach the staging Odoo credential to both lookups and the create node. The duplicate check uses the opportunity's email and international phone fields. |
| Desk assignment | In **Normalize & Qualify**, replace the relevant desk's user ID of `0` with a real Odoo `res.users` ID. Leaving `0` keeps the desk label in the description and omits `user_id`. |
| Slack | Replace `REPLACE_WITH_SLACK_CHANNEL_ID` on the duplicate, new-lead, and review notifications. |
| WhatsApp | Replace `REPLACE_WITH_PHONENUMBERID_1` and select an approved welcome template and language in **Welcome WhatsApp**. The export expects a template without required variable components. |
| Gmail | Attach a staging mailbox credential to **Welcome Email**. |

Provide separate `email_opt_in` and `whatsapp_opt_in` fields on the form. Each channel recognizes boolean `true` or the strings `yes` and `true` as opt-in. Other values, including missing fields, suppress that channel. Keep opt-in mappings aligned with the form's actual wording.

Use a normalized international phone, such as `+12025550108`, for existing CRM rows. The workflow scores clearly formatted AED amounts and recognizes `K` and `M` abbreviations. Budget ranges and amounts labeled in another currency receive no budget score.
