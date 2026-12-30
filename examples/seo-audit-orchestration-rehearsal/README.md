# Offline SEO Audit Orchestration Rehearsal

Illustrative, inactive n8n workflow for rehearsing batch coordination of a multi-site technical and measurement audit. It is intentionally distinct from the existing [traffic collector orchestrator](../../workflows/19-master-traffic-orchestrator/README.md), which focuses on traffic monitoring collectors.

## Source review and scope

A separate unpublished source workflow was observed in the editor on 29 December 2026. Its documented architecture loads an active-site configuration, validates it, loops over batches, invokes health, technical, on-page, Search Console, GA4, content/keyword and PageSpeed audit stages, then scoring, AI analysis, storage and reporting. Source notes describe read-only website checks, report-only writes, per-site error isolation and a two-site test mode. These are observed design statements, not proof of deployed behavior. Its execution history displayed no executions. Original source JSON and child-workflow exports were not available.

This example is a new offline implementation of selected coordination concepts, **not a direct source export or full audit implementation**. It has no schedule, no external requests, no credentials, no persistent storage and no outbound notifications. Stage results are supplied as synthetic fixture values; a simulated `ok` does not establish website health.

## Trigger, inputs, steps and outputs

- Trigger: manual execution only, starting with built-in synthetic defaults.
- Optional input to the Code node: one JSON item containing `config` (boolean `testMode`, integer `batchSize` from 1 to 100, array `disabledStages`) and `sites` (fixture IDs, boolean active flags, and optional stage-result maps).
- Validate fixture configuration, exclude invalid, inactive and duplicate rows, cap test mode at two eligible sites, group selected rows into batches, tally per-stage status, isolate errors and assemble one report.
- Output: counts of input, invalid, inactive, eligible, processed and deferred rows, batches, sites with errors, per-stage tallies and per-fixture results. Missing, empty, disabled, error and successful fixture results remain distinguishable.
- Integrations: n8n manual and Code nodes only. The observed source describes external provider and reporting integrations; none are connected in this example.

## Setup and reproduction

Import [workflow.json](workflow.json) into a disposable n8n instance and keep it inactive. The default manual run uses harmless fixtures; to supply custom fixtures, use the local test harness or a separate test input node. Never use customer/site configuration or live credentials in this example.

Run `node test-orchestration.mjs` from this folder to execute the exact exported Code-node text with a mocked n8n input helper. [Validation report](validation.json) records the actual SHA-256 fingerprint and 14 passing local checks, including 320 synthetic site rows across 16 batches, the two-site test limit, invalid/inactive and duplicate exclusion, partial batches and error isolation. There were no external requests. Actual child-workflow functionality, configured live integrations and production scheduling remain unverified.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: 320 fictional sites in 16 batches with one isolated error. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Cloud configuration review — 30 December 2026

[Source controls and findings](../../docs/evidence/2026-12-30/seo-master-orchestrator-source-controls.json) · [Local synthetic predicate regression](source-predicate-regression.mjs).

The unpublished cloud design has no visible saved executions. The actual configuration sets batch size 5 and test mode true; the filter limits valid sites to two but returns all invalid active rows for error handling and counts all active rows as planned. The independent example uses different counting and exclusion rules. Seven synthetic checks reproduce selected source behavior; these are not native executions of the cloud source. The cloud code's URL scheme checks, typed property fields, duplicate identity, UTC date windows and run tally isolation require connected acceptance. Run the new offline script with `node source-predicate-regression.mjs`. No production or external-provider changes.
