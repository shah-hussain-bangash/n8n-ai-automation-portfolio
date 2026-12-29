# CRM Backup File Receiver

A small demonstration of receiving an already-created backup file from an authorized caller and uploading it to a configured Google Drive test folder. It does not create a backup, restore a CRM, schedule a job or send notifications.

## Trigger, inputs and steps

1. An authenticated HTTP POST reaches the example webhook. Configure a dedicated n8n Header Auth credential; no credential is included.
2. The workflow acknowledges receipt immediately. The expected input is a multipart file in binary field `file` with a filename.
3. The Google Drive upload node reads that binary field and uses its filename for the uploaded file. Configure a disposable drive and folder.
4. Inspect the execution result and independently confirm the destination file exists. An HTTP acknowledgement alone does not prove the upload succeeded.

## Integrations and outputs

n8n Webhook and Google Drive. Intended output is a Drive upload receipt and file in the configured folder. The example contains no actual backup data, production endpoint, account IDs or credentials.

## Setup

- Import [workflow.json](workflow.json) into a disposable n8n instance; it is inactive. This is a manually authored example, not the original source export.
- Select a dedicated test Header Auth credential and test Drive credential with limited access. Replace the two Drive/folder placeholders and configure a test-only path.
- Use a harmless synthetic file (never a CRM export) for setup. Verify authentication, multipart field mapping, filename handling, actual uploaded file, and failure on missing or invalid credentials and missing files before using the workflow.
- Do not activate or connect it to a production CRM. For a real backup system, design encrypted storage, retention, duplicate/retry control, upload confirmation, failure alerting and periodic restore testing independently.

## Verified evidence and limitations

A read-only source-editor review on 29 December 2026 confirmed an authenticated POST, immediate response, a binary-file Google Drive upload and a downstream notification. The notification is excluded from this example. The source execution history displayed no executions; neither backup delivery nor restore was verified. The original JSON was unavailable. The illustrative node versions follow the repository's existing examples rather than a verified source revision.

[Static validation](validation.json) records eight checks of this example's configuration, including inactive state and placeholder destinations. The original static report was not an n8n runtime import or connected upload test. No live test was initiated, and no production configuration was changed.

### Native inactive import (29 December 2026)

[Successful isolated import evidence](../../docs/evidence/2026-12-29/editorial-backup-native-n8n.json) verified inactive round-trip configuration, connections, credential-free state, authenticated POST settings and the placeholder binary upload target. No webhook listener, authentication request, actual file upload or restore was performed; connected testing remains pending.
