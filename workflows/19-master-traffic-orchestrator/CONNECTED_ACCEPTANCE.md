# Connected acceptance for website monitoring

The [archived n8n rehearsal](../../docs/evidence/2026-12-16/traffic-controller-and-collectors-native.json) covers six controller cases and five cases using the five collector exports. Provider responses were simulated, and Sheets and Slack mappings were captured locally.

## Set up one isolated run

1. Identify a dedicated Google test spreadsheet and a Slack test channel. Confirm permission to append one `Workflow_Log` row and send one summary to those destinations.
2. Import the five collectors in [the documented order](README.md#collector-import-and-mapping-order) into a test n8n instance. Map their installation IDs in an inactive copy of the orchestrator and use a manual trigger for this test.
3. Use one authorized test website. Give it a unique `Website_ID` and an active inventory row. Add a second, inactive row to verify the filter. Record the expected date and time zone, the host, and which provider inputs are configured.
4. Point the collector write actions at test sheets. Fill the provider credentials and the properties for this site through n8n. Check that the `Websites`, output and `Workflow_Log` tabs point at the test spreadsheet and the Slack node points at the approved channel.

## Compare output from the same execution

| Check | Pass condition | Save for review |
| --- | --- | --- |
| Controller and collectors | Exactly one active website reaches all five configured collectors. The inactive row has no collector executions. Provider responses are recorded as success, valid no-data or failure according to the observed result. | n8n execution ID, workflow fingerprints and per-collector outcomes for the active ID |
| Sheets log | One test `Workflow_Log` row has the final `Run_At`, `Websites_Processed`, `Errors_Count` and `Status` from the same KPI result. | Redacted row capture and run timestamp |
| Slack delivery | One message appears in the expected channel. Its timestamp, site count, status and alert IDs agree with the Sheets log and controller output. | The message reference and a redacted capture |
| Failure behavior | Reproduce an unavailable log destination and a wrong-website response using the isolated rehearsal. Confirm the summary still runs after the log error and the wrong result becomes a warning on its paired input. | The fixture run URL and exported JSON |

Record the successful live endpoint receipts before describing the workflow as connected. If the Sheets operation or Slack send returns an uncertain result, check the test tab and channel for the exact controller timestamp before rerunning. End the test after collecting one correlated result, leave the copy inactive, and agree on the retention or removal of the test row and message with the owner. Keep OAuth credentials, private resource links and customer information out of the public evidence.

## Evidence record

| Field | Value |
| --- | --- |
| Test owner and date | |
| Controller execution ID and SHA-256 | |
| Active test website ID and covered collector properties | |
| Sheets log row reference | |
| Slack message reference | |
| Observed result and differences | |
| Cleanup owner and status | |
