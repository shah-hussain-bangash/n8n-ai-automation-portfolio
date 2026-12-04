# Proposed n8n server CLI documentation update

**Status:** Draft for upstream review. The upstream contribution process requires the account owner to accept the contributor agreement.

**Target:** [Start a workflow in the n8n server CLI guide](https://github.com/n8n-io/n8n-docs/blob/main/docs/deploy/host-n8n/configure-n8n/use-the-command-line.md#start-a-workflow).

## Proposed addition

Use `--rawOutput` to omit the execution-result banner and print the workflow execution result as JSON.

```bash
n8n execute --id <ID> --rawOutput
```

The execution result is logged at the informational level, so keep `N8N_LOG_LEVEL` at `info` or a more verbose level when capturing it. Initialization and execution diagnostics can still appear in the command output. If your script parses the result, verify that it can distinguish the JSON execution record from those messages.

## Verification

Tested the self-hosted server CLI in n8n 2.50.6 on an isolated database. Importing an inactive fixture and passing `--rawOutput` with `N8N_LOG_LEVEL=info` produced a parseable execution record. With `N8N_LOG_LEVEL=error`, the same command omitted the informational execution output. The [collector rehearsal](../scripts/rehearse_collectors.py) uses the behavior and verifies branch and transformation outcomes.
