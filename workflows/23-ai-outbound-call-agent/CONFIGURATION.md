# Configuration

Configure the resources and credentials after importing the inactive workflow.

| Setting | Purpose |
| --- | --- |
| `ELEVENLABS_AGENT_ID` | Agent ID sent as `agent_id` |
| `ELEVENLABS_PHONE_NUMBER_ID` | ElevenLabs phone number ID sent as `agent_phone_number_id` |
| Sheet `Phone` column | Store the international number as text with its leading `+` |
| ElevenLabs HTTP header credential | Authenticate the outbound call and conversation lookup |

## Credential types present in the source

`googleSheetsOAuth2Api`, `googleSheetsTriggerOAuth2Api`, `httpHeaderAuth`

This is an inventory of exported credential types, not an exhaustive list of required connections. Nodes with empty configuration may require additional credentials.

## Existing source placeholders

No legacy placeholder markers detected.

## Google Sheets mapped columns

Set the spreadsheet and tab on both Sheets nodes. Configure a stable key for matching the existing lead row and map the outcome columns explicitly. The current export has no explicit column mappings.

## Public-export preparation

Workflow activation disabled; exported account credential references, cached resource labels/links and deployment metadata removed; hardcoded contact and resource values replaced. The workflow sends a call request for an eligible lead with a valid international phone number. A missing conversation ID, rejected call, or incomplete result requires review before replay.
