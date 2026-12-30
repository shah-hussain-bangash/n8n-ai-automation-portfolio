# Offline Cross-Channel Reply Pool Review (Project 41)

## Purpose
Review already-classified synthetic reply events from two channels, hold matched interest for a human, and suppress conflicting or opted-out leads. This illustrative example complements Projects 02, 03, 04, 11, 21 and 40 rather than reproducing their outreach, email, template, customer-service, CRM or upstream candidate-matching functions.

## Trigger and inputs
Manual trigger; supply a synthetic JSON fixture to the Code node (the bare trigger has no input lists and is rejected). Fields: `knownLeads` and `suppressedLeads` are arrays of fictional fixture IDs; `events` contains `eventId`, `leadId`, `channel` (email or whatsapp) and caller-supplied `intent` (interested, not_interested, opt_out or unknown). Maximum 100 entries per list. Example:

```json
{"knownLeads":["fixture-a"],"suppressedLeads":[],"events":[{"eventId":"fixture-1","leadId":"fixture-a","channel":"email","intent":"interested"}]}
```

## Workflow steps and outputs
1. Validate bounded fixture input and suppression membership.
2. Deduplicate identical event IDs and reject conflicting replays.
3. Exclude unmatched leads; aggregate supplied intentions by known lead across channels.
4. Give suppression priority over interest; hold negative/conflicting or unknown intent.
5. Return review-only candidate IDs, reasons and counts; send and write are always disabled.

No input message body is needed or returned. The example does not infer intent, verify identity, persist suppression between runs or deliver messages. A real integration would require authenticated source adapters, durable consent and identity checks, and separate approval and data-handling controls.

## Integrations and setup
The observed private editor showed email/WhatsApp normalization, matching/classification and lead-pool update groups. This independent example uses only a Manual Trigger and Code node; it has no Gmail, WhatsApp or CRM connections. Import [workflow.json](workflow.json) into a disposable n8n instance if desired, keep it inactive, and supply fictional fixture input to the Code node. For the verified offline reproduction, use Node.js:
```sh
node test-fixtures.mjs
```

## Verified evidence — 29 December 2026
A separate unpublished source design was observed in a read-only editor review; its execution history showed no saved executions. The original source JSON was not obtained. This is a newly authored illustrative workflow, not a sanitized source export.

[Validation report](validation.json) records 15 passing local fixture/static checks on the exact Code-node JavaScript (including opt-out precedence, replay conflict, unknown intent, unmatched lead, bounds and no send/write). It includes a SHA-256 fingerprint of the example JSON. No connected test, provider call, actual message, lead-pool write or production change is claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/crm-review-native-n8n.json) verified the inactive round-trip import and two terminal executions in temporary seeded copies preserving the original Code-node parameters: opt-out and suppression precedence, uncertainty, replay handling, conflict rejection and no-send/no-write. The source fingerprint was verified against main. Synthetic evidence only; no production or connected provider validation.

## Extended reply lifecycle candidate

[Inactive lifecycle candidate](lifecycle-candidate/README.md) · [54/54 local fixture checks](../../docs/evidence/2026-12-30/cross-channel-reply-lifecycle-candidate.json). Adds conservative coverage and unresolved opt-out holds, explicit review permission, freshness and identity-scoped replay. [Native evidence](../../docs/evidence/2026-12-30/cross-channel-reply-lifecycle-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52711916899). 18/18 native checks (one inactive import and seventeen executions, including four rejected inputs), 173 recorded terminal assertions and 54/54 local tests repeated in CI. Disposable n8n 2.50.6; no actual messages, provider calls, CRM writes, follow-up scheduling or production acceptance. Runtime dependency and action deprecation warnings require separate review.
