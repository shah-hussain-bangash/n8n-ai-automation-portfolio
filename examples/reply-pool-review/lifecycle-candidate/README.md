# Project 41 — Cross-channel reply lifecycle and follow-up review

Independent inactive reference extending the [offline reply pool example](../README.md). Consumes **already classified fictional reply events** supplied by the caller; it does not infer sentiment, inspect actual messages, send replies or update a CRM.

## Reproduction

Import [workflow.json](workflow.json) in disposable n8n, keep inactive, and seed exactly one input item with [sample-input.json](sample-input.json). The bare trigger fails closed. Run `node test-fixtures.mjs` to test the exact exported Code node.

```mermaid
flowchart LR
 A[Fictional email and WhatsApp event records] --> B[Validate batch and declared coverage]
 B --> C[Channel-scoped replay check]
 C --> D[Group matched synthetic lead IDs]
 D --> E[Opt-out and conflict precedence]
 E --> F[Review permission and freshness]
 F --> G[Coverage and unresolved opt-out guard]
 G --> H[Human review only]
 E --> I[Suppression review proposal]
```

## Input contract

- One item with scope `synthetic_offline_only`, fixture batch ID and exact UTC-second observation cutoff.
- Known-lead list (unique fixture IDs and explicit boolean follow-up review permission) and required suppression ledger (unique fixture IDs), each capped at 1,000.
- Both email and WhatsApp declared coverage: complete, partial or unavailable. Coverage values are not authenticated provider evidence.
- At most 5,000 events with channel, fixture event and lead IDs, fixture evidence ID, UTC occurrence time no later than cutoff, and one supplied intent: interested, question, not_interested, opt_out, unknown, automatic_reply.
- Event IDs are scoped to the channel; identical normalized records are deduplicated and contradictory replay rejects the entire batch. Event ID equality across different providers is not identity proof.

## Disposition and follow-up controls

For each matched lead with events, suppression or any observed opt-out always takes priority, even for old events or incomplete coverage. New matched opt-outs produce review-only suppression proposals, not durable changes. Negative replies override positive signals; unknown or automatic replies hold review. Positive signals older than 30 days are stale. Review permission is required and both channels must have declared complete coverage. If an unmatched opt-out exists, all otherwise eligible candidates are held for identity resolution; unmatched identities never appear in the output. A matched question is prioritized as a question review, not a promised reply.

Counts reconcile by unique channel/event identity and lead disposition. A candidate means only that a human may review supplied evidence; no actual send, write or scheduling can occur. Extra message or contact fields are ignored, and event/evidence IDs and timestamps are not propagated in individual output rows. Fixture lead IDs and batch timestamp are retained for review.

## Evidence and limitations

[54/54 local synthetic checks](../../../docs/evidence/2026-12-30/cross-channel-reply-lifecycle-candidate.json) passed on the exact exported Code node. Tests cover opt-out precedence, cross-channel identity, conflicts, input bounds, UTC timestamp and freshness boundary, missing coverage, permission, unmatched opt-out hold, privacy and counts.

The 30-day window, conservative batch-wide unmatched opt-out hold and precedence are illustrative independent policy choices. No actual communication classification, AI model, Gmail/WhatsApp provider connection, consent verification, durable suppression or replay processing, message delivery, security audit or production acceptance has been established.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/cross-channel-reply-lifecycle-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52711916899). 18/18 native checks (one inactive import and seventeen executions, including four rejected inputs), 173 recorded terminal assertions and 54/54 local tests repeated in CI. Disposable n8n 2.50.6; no actual messages, provider calls, CRM writes, follow-up scheduling or production acceptance. Runtime dependency and action deprecation warnings require separate review. The original was imported inactive, and each execution retained the exact terminal Code node. Independently calculated workflow and code fingerprints match the hosted results. No model invocation or actual consent/identity verification.
