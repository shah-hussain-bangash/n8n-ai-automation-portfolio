# AI Video Generation and Delivery

Prompt form submission, RapidAPI Veo task creation and polling, video download, Google Drive upload and email notifications.

**Status:** Inactive by default. Request serialization, prediction routing, binary download, and notification routing were exercised in isolated n8n runs.

## Architecture

Entry points: `On form submission`

Integrations: RapidAPI Veo provider, Google Drive, SMTP email.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Run a connected rehearsal with an approved prompt, a private test folder, and a test SMTP recipient before activation.

## Review before activation

- Confirm the configured RapidAPI model version and prediction response fields. Set the exact trusted hostname for the provider's HTTPS video output.
- Attach Basic Auth to the form and configure the RapidAPI Header Auth, Drive, and SMTP credentials.
- Choose a Drive folder with access for the notification recipient. The workflow sends a link to the uploaded file after validating its ID. Access follows the folder permissions.

## Validation

The corrected export passed **9 of 9** local tests in n8n 2.50.6. The original passed **1 of 9**. The checks covered prompt serialization, missing task IDs, queued and canceled tasks, a five-check polling limit, provider errors, an unapproved output host, a non-video response, and a missing Drive file ID.

![Nine local execution results for AI Video Generation and Delivery](../../docs/images/execution-evidence/ai-video-generation-and-delivery.png)

[Execution evidence](../../docs/evidence/2026-12-15/ai-video-generation-and-delivery.json) · [Structural validation](validation.json). The tests used a loopback API with simulated Drive and SMTP. Form sign-in, real wait intervals, provider billing, and live video delivery are outside the verified scope.

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| On form submission | `n8n-nodes-base.formTrigger` | default |
| Wait for API Response | `n8n-nodes-base.wait` | default |
| API Request: Check Task Status | `n8n-nodes-base.httpRequest` | default |
| Evaluate Prediction Status | `n8n-nodes-base.code` | default |
| Condition: Task Output Status | `n8n-nodes-base.switch` | default |
| Wait for Task to Complete | `n8n-nodes-base.wait` | default |
| Send Email: API Error - Task ID Missing | `n8n-nodes-base.emailSend` | default |
| Upload File to Google Drive | `n8n-nodes-base.googleDrive` | default |
| Send Email: API Error - Task Failed | `n8n-nodes-base.emailSend` | default |
| Confirm Drive Upload | `n8n-nodes-base.if` | default |
| Condition: Check Task Id | `n8n-nodes-base.if` | default |
| Veo 3 Fast API Processor | `n8n-nodes-base.httpRequest` | default |
| Send an email : Video Link | `n8n-nodes-base.emailSend` | default |
| Download Video | `n8n-nodes-base.httpRequest` | file response |
| Check Downloaded Video | `n8n-nodes-base.if` | default |

## Source

Prepared from the owner-supplied export `Generate videos automatically with Veo3 Fast API, Google Drive & email notifications.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. The execution image summarizes the local test results.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Form with prompt |
| Control | Form submission |
| Expected output | Drive link sent after file confirmation |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Submit a synthetic prompt containing quotation marks. Confirm the task ID, bounded polling, expected media host, Drive file ID and notification to a test recipient.
3. Return a cancellation, missing ID, untrusted media host or non-video payload. Check that no success notice is issued. After an uncertain upload look for the Drive file before rerunning.

### Evidence and reproduction

- The archived test used a local Veo stand-in and simulated Drive and SMTP. Video generation quality, connected form login and billing remain to be measured. [9/9 cases](../../docs/evidence/2026-12-15/ai-video-generation-and-delivery.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
