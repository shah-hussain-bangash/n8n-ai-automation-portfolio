# Configuration

Original account values are not included. Configure the resources in these nodes after import. Numbered placeholders distinguish original resource values; use the same replacement wherever a placeholder repeats. Do not treat placeholders as usable credentials.

| Node | Public placeholder |
| --- | --- |
| Get row(s) in sheet | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |
| Create a post | `REPLACE_WITH_PERSON_1` |
| Update row in sheet | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |
| Send message and wait for response | `REPLACE_WITH_CHATID_1` |
| Send a photo message | `REPLACE_WITH_CHATID_1` |
| Search files and folders | `REPLACE_WITH_FOLDERID_1` |
| Get row(s) in sheet1 | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |
| Create a post1 | `REPLACE_WITH_PERSON_1` |
| Update row in sheet1 | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |
| Mark row Publishing | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |
| Hold row for LinkedIn reconciliation | `REPLACE_WITH_DOCUMENTID_1`, `REPLACE_WITH_SHEETNAME_1` |

## Credential types present in the source

`anthropicApi`, `googleDriveOAuth2Api`, `googleSheetsOAuth2Api`, `linkedInOAuth2Api`, `telegramApi`

This is an inventory of exported credential types, not an exhaustive list of required connections. Nodes with empty configuration may require additional credentials.

## Existing source placeholders

No legacy placeholder markers detected.

## Google Sheets mapped columns

`Category`, `Generated Post`, `ID`, `LinkedIn URL`, `Publish Date`, `Status`, `Topic`

## Public-export preparation

Workflow activation disabled; exported account credential references, cached resource labels/links and deployment metadata removed; hardcoded contact and resource values replaced. Source files remain unchanged. Existing node logic, layout and connections are retained.

## Publication claims

Run [publish-claims.sql](publish-claims.sql) once in PostgreSQL as the database owner. Give the workflow role `USAGE` on the schema and `INSERT` and `SELECT` on `public.linkedin_publish_claim`. Connect the **Acquire LinkedIn publication claim** node to that role using n8n credentials.

Replace `REPLACE_WITH_LINKEDIN_QUEUE_KEY` in that node’s query parameters with a stable key for this sheet and LinkedIn publishing queue. Copies publishing the same queue must share the database, key and stable sheet **ID**. Give independent queues distinct keys and never reuse an ID for a different post within the same queue.

Claims have no automatic expiry. If an execution is interrupted or publication is uncertain, check the saved execution and LinkedIn before moving the row back to **Pending**. Keep the claim for posts that were published. Only an operator should remove a claim for an unpublished row, after confirming its execution ended. Match the exact queue key, source ID and recorded execution ID when removing the claim.

The restart rehearsal expects a disposable local PostgreSQL database and role both named `linkedin_fixture`, with `psql` available. Set `LINKEDIN_TEST_PG_PASSWORD` and optionally `LINKEDIN_TEST_PG_PORT` (default 5432). It uses loopback only, applies the fixture schema and creates a unique queue key per run.
