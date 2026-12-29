# AI Editorial Topic Queue

An upstream editorial-planning workflow that prepares structured topic candidates for a separate approval-based post publisher. It does not publish content or send messages.

## Workflow

1. A schedule triggers a read of existing topics in a sandbox spreadsheet.
2. A Code node formats the existing topic history and normalizes it for duplicate detection.
3. Google Gemini receives an example editorial prompt requesting eight topic objects with one of four allowed pillars.
4. A Code node validates the model response, rejects malformed or duplicate entries, and maps valid suggestions to queue rows.
5. A Google Sheets append node stores the candidates with status `not_used`. A separate [post publisher](../../workflows/10-ai-post-generator-publisher/README.md) can consume such rows after separate setup.

Input: spreadsheet rows with a `topic` column. Output columns: `id`, `pillar`, `topic`, `source_notes`, `status`, `date_used`. Integrations: Google Sheets, Google Gemini and n8n Code nodes. No publishing node is included.

## Setup

- Import [workflow.json](workflow.json) into an isolated test n8n instance. It is inactive and uses an illustrative UTC schedule, not a production schedule.
- Create a disposable spreadsheet with all six named columns. Replace the two spreadsheet and sheet-name placeholders with test destinations and select test Google Sheets and Gemini credentials. Confirm model availability and provider quota.
- Inspect the example prompt and run manually with synthetic topics; check that eight valid rows are appended only after successful validation. Do not activate until a connected rehearsal verifies configuration, costs and writes.
- This example is not a concurrency-safe reservation system. Serialize runs and independently review spreadsheet writes before retrying an uncertain append.

## Sanitization and improvements

Derived from an owner-provided workflow export, retaining its six-node topology and queue schema. The public example uses a generic title, example prompt and schedule, regenerated node identifiers, placeholder test destinations, and no credentials or pinned data. No source workspace metadata is included. The two Code nodes were hardened: normalized duplicate detection, exact batch-size and pillar checks, blank-topic rejection, and error text that does not echo raw model responses. These changes apply only to the public example, not a deployed workflow.

## Verified evidence

[Validation report](validation.json) records 15 passing local Node.js fixture and static structure checks. [Reproduce](test-topic-queue.mjs) with `node test-topic-queue.mjs` from this folder. The report includes a SHA-256 fingerprint of the tested export. Tests execute the actual exported Code node strings with synthetic inputs and mocked n8n helpers. They are not proof of live model response quality, billing, scheduling, or spreadsheet delivery. Connected testing remains pending.


### Hosted import round trip (28 December 2026)

[Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52275013351) at commit `bef0187177d00b2c8278fde43a8a0746b2941dc4` verified this export alongside four other public examples in a disposable n8n 2.50.6 instance. The import/export checker preserved node configurations and connections, confirmed inactive and credential-free state, and reran all 15 local checks against the archived fingerprint. The import, fixture and evidence-upload steps all succeeded. [Execution artifact](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52275013351/artifacts/18042241587) (GitHub lists expiry on 4 January 2027). The six-node topic workflow itself was not executed against Google Sheets or Gemini; connected execution remains pending.

### Native Code-node execution (29 December 2026)

[Successful isolated rehearsal](../../docs/evidence/2026-12-29/editorial-backup-native-n8n.json) verified this inactive export's exact fingerprint and the original two Code-node parameters in temporary manual copies. Both plain and fenced fictional model responses produced eight unique unused rows; duplicate prior topic and wrong batch size were rejected. No Google Sheets or Gemini calls, schedule, append or publishing took place.

### Supplemental editorial safety review

[Inactive advisory workflow](editorial-safety-review.json) · [Native test harness](../../scripts/check_editorial_safety_runtime.py)

This separate manual-trigger prototype reviews synthetic candidate batches, provider errors and proposed publication requests. It preserves the original six-node topic-queue example and does not execute or modify it.

```mermaid
flowchart LR
  A["Synthetic input"] --> B["Review decision"]
  B --> C["Hold / reconcile"]
  B --> D["Review reservation"]
  B --> E["Review bounded retry"]
  B --> F["Review publication"]
  C --> G["Human review only"]
  D --> G
  E --> G
  F --> G
```

- Candidate review uses Unicode NFKC, case, punctuation and whitespace normalization, eight valid topics, and a complete supplied ledger snapshot. It checks queued, reserved and published topics. It does not detect all semantic duplicates.
- Transient model errors (429, 502, 503, 504) can produce a recommendation for a maximum of three attempts and a minimum delay of 30 or 60 seconds, respecting bounded numeric Retry-After. Authentication errors, exhausted budgets or unsupported delays are held.
- An uncertain append result requires reconciliation; no automatic duplicate append is allowed.
- Publication review requires a matching reservation and exact supplied approval for ID, pillar, topic and draft content. Any changed draft is held. Approval authenticity and atomic reservation must be independently verified by a future trusted system.

All output paths disable writes, automatic retries and publishing. The prototype trusts synthetic snapshots only; it is not a durable ledger, distributed lock, credentialed integration, real approval service or production-ready publisher. Do not attach its outputs to provider actions without independent atomic reservation, verified approvals and connected tests. No production changes.

[Native verification](../../docs/evidence/2026-12-29/editorial-safety-native-n8n.json) · [Successful Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52515428720): 21/21 synthetic decision cases in two native executions, plus the inactive gate round-trip. The bare manual trigger held, Unicode and punctuation variants were rejected as duplicates, transient errors recommended bounded waits, and missing/changed approval and conflicting or published reservations held. Every output disabled writes, automatic retries and publication. The original source-derived example's fingerprint remained unchanged.
