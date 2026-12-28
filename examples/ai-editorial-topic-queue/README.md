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

[Validation report](validation.json) records 15 passing local Node.js fixture and static structure checks. [Reproduce](test-topic-queue.mjs) with `node test-topic-queue.mjs` from this folder. The report includes a SHA-256 fingerprint of the tested export. Tests execute the actual exported Code node strings with synthetic inputs and mocked n8n helpers. They are not proof of n8n runtime import, live model response quality, billing, scheduling, or spreadsheet delivery. Connected testing remains pending.


The existing isolated repository rehearsal now includes this example in its inactive, credential-free n8n import/export round trip and checks the local fixtures against the archived fingerprint. Hosted execution evidence must be read from the matching GitHub Actions run; no connected Gemini or Sheets execution is performed.
