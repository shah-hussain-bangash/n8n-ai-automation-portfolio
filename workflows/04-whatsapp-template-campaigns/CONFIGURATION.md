# Configuration

Use Google Sheets OAuth for `Read campaign recipients` and replace `REPLACE_WITH_DOCUMENTID_1` and `REPLACE_WITH_SHEETNAME_1` with the campaign spreadsheet and tab. For the CSV path, attach an HTTP Basic Auth credential to `On form submission`. The file field accepts CSV files.

Both inputs use the same headers.

| Header | Required value |
| --- | --- |
| `Phone number` | A plain-text number with a leading plus sign and country code. The workflow removes spaces, parentheses and hyphens before checking the format. |
| `WhatsApp Opt-in` | `yes` or `true` for recipients who have opted in. An explicit `no`, `false`, or `0` suppresses all rows for the same number in a run. |

Give both send nodes WOZTELL credentials, configure the channel and approved template, and map the normalized `Phone number` and any template variables. Verify the provider's submission and delivery results using consented test recipients.

The inactive export has a disabled sheet update node. A connected writeback requires a real sheet key, destination columns and a provider outcome mapping. The validation pass deduplicates each input list in memory. A separate campaign ledger is needed to track submissions across workflow runs.
