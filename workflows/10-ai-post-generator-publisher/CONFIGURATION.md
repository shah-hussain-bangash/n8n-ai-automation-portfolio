# Configuration

| Integration | Setup |
| --- | --- |
| Google Sheets | Replace `REPLACE_WITH_DOCUMENTID_1` and `REPLACE_WITH_SHEETNAME_1` wherever they appear. Attach Google Sheets credentials to the topic read and both update nodes. |
| Gemini | Attach the Gemini credential and select a supported text model. |
| Telegram | Replace `REPLACE_WITH_CHATID_1` in the approval and notification nodes. Use a review chat with authorized approvers. |
| Unsplash | Configure the same Header Auth credential on **Searching in Unsplash** and **HTTP Request2**. Set the header name to `Authorization` and the value to `Client-ID <access-key>`. |
| LinkedIn | Set `REPLACE_WITH_ORGANIZATION_1` to the destination organization ID and attach credentials authorized to publish for it. **Create a post** uses the binary `data` field for the approved photo. |

The topics tab needs `id`, `topic`, `status`, `pillar`, `source_notes`, and `linkedin_urn` headers. Give each topic a unique non-empty ID as plain text. Use `not_used` for eligible topics. The workflow writes `publishing` and `used` to the same status column. Keep only one publishing run active at a time.

[Unsplash API guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines) · [LinkedIn node documentation](https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.linkedin/)
