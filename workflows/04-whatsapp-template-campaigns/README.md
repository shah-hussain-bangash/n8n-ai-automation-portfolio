# WhatsApp Template Campaigns

Google Sheets and CSV campaign inputs, opt-in and recipient validation, and WOZTELL template sends.

**Status:** Inactive by default. Both recipient paths passed isolated n8n execution with synthetic data.

## Architecture

Entry points: `When clicking ‘Execute workflow’`, `On form submission`

Integrations: WOZTELL community node, Google Sheets.

## Setup

1. Import [workflow.json](workflow.json) into a compatible n8n installation. Verify that every node type and exported node version is supported.
2. Create the service credentials and replace all values listed in [CONFIGURATION.md](CONFIGURATION.md), including any existing source placeholders.
3. Configure destination resources, expected field names, template mappings and access scopes. Use isolated test accounts and synthetic data.
4. Test with an approved template and consented test recipients before activation. Use [CONFIGURATION.md](CONFIGURATION.md) for the list format and form credentials.

## Review before activation

- Requires the community node package @woztell-sanuker/n8n-nodes-woztell-sanuker on an n8n deployment that supports it.
- Set the WOZTELL channel, approved template, language, and variables in both send nodes. Map the recipient from the normalized `Phone number` field using the format required by the configured channel.
- The CSV upload form uses Basic Auth. Attach the form credential after import.
- Sheet status writeback is disabled. Configure it separately with a stable row key and provider outcome. Duplicate filtering applies within one run. Review previously submitted campaigns before rerunning a list.

## Validation

The corrected export passed **8 of 8** isolated scenarios in n8n 2.50.6. The original passed **1 of 8**. Tests exercised the native CSV extractor and both recipient loops with simulated sheet reads and provider attempts. Live provider delivery, form authentication, wait timing, and status writeback remain outside the verified scope.

![Eight execution results for WhatsApp template campaigns](../../docs/images/execution-evidence/whatsapp-template-campaigns.png)

[Execution evidence](../../docs/evidence/2026-12-15/whatsapp-template-campaigns.json) · [Structural validation](validation.json)

## Node inventory

| Node | Type | Exported operation |
| --- | --- | --- |
| When clicking ‘Execute workflow’ | `n8n-nodes-base.manualTrigger` | default |
| Validate sheet recipients | `n8n-nodes-base.code` | default |
| Send message template | `@woztell-sanuker/n8n-nodes-woztell-sanuker.woztell` | sendTemplates |
| Loop Over Items | `n8n-nodes-base.splitInBatches` | default |
| Update row in sheet | `n8n-nodes-base.googleSheets` | update (disabled) |
| Wait | `n8n-nodes-base.wait` | default |
| On form submission | `n8n-nodes-base.formTrigger` | default |
| Extract from File | `n8n-nodes-base.extractFromFile` | csv |
| Validate CSV recipients | `n8n-nodes-base.code` | default |
| Send message template1 | `@woztell-sanuker/n8n-nodes-woztell-sanuker.woztell` | sendTemplates |
| Loop Over Items1 | `n8n-nodes-base.splitInBatches` | default |
| Wait1 | `n8n-nodes-base.wait` | default |
| Read campaign recipients | `n8n-nodes-base.googleSheets` | read |

## Source

Prepared from the owner-supplied export `Send WhatsApp bulk template messages from Google Sheets or CSV via WOZTELL.json`. Existing in-workflow attribution and public reference links are retained where present; no sole-authorship claim is made for third-party templates or nodes. The execution image summarizes the local test results.

## Operator verification

| Field | Workflow contract |
| --- | --- |
| Input | Manual run or CSV form, Sheets recipients |
| Control | Opt-in and eligibility checks |
| Expected output | Accepted recipient requests |

1. Import the inactive [workflow export](workflow.json). Configure the named credentials and test destinations using the [configuration guide](CONFIGURATION.md).
2. Run the sheet path and upload a CSV with consented, opted-out, invalid and duplicate numbers. Only eligible normalized recipients should reach a WOZTELL test submission.
3. Replay a list only after checking the provider's previous submissions. Duplicate filtering is scoped to one run, and sheet status writeback needs a configured stable row key.

### Evidence and reproduction

- The archived tests exercised CSV extraction and both send loops with simulated provider requests. Check form auth, template variables and delivery with consented test devices. [8/8 cases](../../docs/evidence/2026-12-15/whatsapp-template-campaigns.json).
- To reproduce the workflow's behavior, import the export into an isolated n8n instance and run the checks above with test credentials and destinations. Start with the saved inputs and observed outcomes in the archived report.
