# Offline SEO Advisory and Storage Contract

A combined example of two distinct downstream concepts: an advisory-only AI analysis boundary and replay-safe reporting persistence. It complements the [scoring lifecycle example](../seo-scoring-lifecycle/README.md).

## Source review

Two unpublished callable designs were observed in the source editor on 29 December 2026. One prepares a bounded audit summary, requests structured AI recommendations and labels AI failure or disabled state; its documentation describes advisory-only output. The other validates a reporting bundle and upserts keyed reporting tables, with separate table outcomes. Both source execution histories displayed no saved executions. Original source JSON and reporting-database access were not obtained. The observed designs are not proof of live model or database behavior.

## Trigger, inputs, steps and outputs

Manual trigger; optional Code-node input: synthetic `siteId` and `runId` (both start with `fixture-`), optional 0–100 score, findings (HTTPS `.invalid` URL, code and P0–P4 severity), boolean `aiEnabled`, and simulated `model` response. The model response can be `error` or `ok` with recommendations referencing a supplied finding ID and bounded suggestion text.

1. Validate deterministic findings and stable keys; reject duplicates and nonfixture inputs.
2. Whitelist and cap the advisory prompt fixture at 20 prioritized findings; omit raw HTML and other fields.
3. Validate the simulated response shape and references; use the deterministic severity, mark suggestions for review and prohibit execution. Disabled, unavailable, invalid and not-supplied states remain distinct. This is structural validation only: it does not establish truthfulness or safety of model-authored text.
4. Produce a synthetic storage bundle with run, issue and advice rows. The workflow itself performs no writes or network calls.

## Disposable storage rehearsal

[rehearse-storage.py](rehearse-storage.py) consumes a synthetic bundle emitted by the actual Code-node fixture runner and performs three-table upserts in an in-memory SQLite database. It verifies initial persistence, idempotent replay, updates of existing keys, a simulated table transaction rollback, dependency blocking and retry, and quoted text via parameter binding. The example uses independent table commits; partial status is not success. It demonstrates no deletion/retention behavior and does not implement the observed production schema or PostgreSQL SQL. A real system must additionally enforce schema constraints, versioning, history semantics and transaction policy.

## Setup and verified evidence

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. The illustrative workflow contains only manual and Code nodes, no credentials, HTTP calls, model nodes, database nodes, schedules or notifications. It is independently authored, not either original source export.

- Run `node test-fixtures.mjs`: [11 passing Code-node fixture/static checks](validation.json).
- Run `python3 rehearse-storage.py`: [five passing actual local SQLite scenarios](storage-validation.json).

The original evidence is synthetic and local; connected OpenAI execution, PostgreSQL persistence, complete production schema and source equivalence remain unverified. Nothing sends, publishes or changes audited websites.

### Native runner compatibility

The first isolated native rehearsal rejected the default synthetic URL in the website-health example. The corrected Code node uses the Node standard URL parser if the global constructor is unavailable. For this **disposable self-hosted test only**, the JavaScript runner allows the `url` built-in module (`NODE_FUNCTION_ALLOW_BUILTIN=url`); no external modules, insecure mode, production settings or provider access are required. Re-run the local checks with `REHEARSE_URL_FALLBACK=1 node test-fixtures.mjs` to simulate the missing global constructor. The corrected native re-verification passed; cloud compatibility is not claimed.

### Native n8n execution evidence

[Successful native rehearsal](../../docs/evidence/2026-12-29/seo-analytics-native-n8n.json) verified the inactive round-trip import and one terminal execution in a temporary seeded copy preserving the exact Code-node parameters: synthetic recommendation stays review-only and cannot execute. The source fingerprint was verified against main. This is synthetic, isolated n8n 2.50.6 evidence only, not an original source export or connected production validation.

## Cloud AI source-control review — 30 December 2026

[Sanitized source observations](../../docs/evidence/2026-12-30/seo-ai-analysis-source-controls.json) · [Reproducible synthetic predicates](ai-source-predicate-regression.mjs). The unpublished cloud AI source has no visible saved runs. Its actual configuration uses GPT-4o with JSON Object format, maximum output 3,000 tokens and temperature 0.2. The prompt demands evidence-based advisory recommendations, but the inspected wrapper accepts any truthy parsed value and count caps retain original array objects. Eleven local cases reproduce behavior including malformed schemas, wrong priority/confidence, unreferenced URL, missing response shape, raw failure output and unbounded item size. The existing independent fixture enforces structural/evidence references; it does not prove actual cloud model behavior or text correctness. Run `node ai-source-predicate-regression.mjs`. Verify exact source, full envelope, privacy/size bounds, strict schema and evidence grounding before connected acceptance. No paid invocation or production modification.

## Cloud storage source-control review — 30 December 2026

[Sanitized evidence](../../docs/evidence/2026-12-30/seo-database-storage-source-controls.json) · [Synthetic source predicates](storage-source-predicate-regression.mjs). The unpublished source shows no saved executions. Three inspected write nodes use positional placeholders and explicit conflict keys but display Connect to Postgres. The graph has no invalid-input gate before writes; the final node returns all six table names and ok without checking write outcomes. Nine offline cases reproduce selected identity, deduplication, null and terminal status predicates. This is not SQL or cloud execution; the existing SQLite example is independent. Run `node storage-source-predicate-regression.mjs`. Verify all SQL bindings, exact schema, identity, transactions and per-table outcome reconciliation with isolated test credentials before any activation.

## Strict advisory evidence candidate — 30 December 2026

[Inactive candidate](strict-advisory-candidate/README.md) · [48/48 local checks](../../docs/evidence/2026-12-30/seo-strict-advisory-candidate.json). Evidence-bound synthetic recommendations, independent P0 review, exact response schema and byte caps. No real model, provider calls or publication; native rehearsal is recorded below.

[Native strict advisory rehearsal](../../docs/evidence/2026-12-30/seo-strict-advisory-native-n8n.json): 14/14 isolated checks, 102 terminal assertions; connected acceptance remains pending.

## Atomic storage candidate — 30 December 2026

[Inactive workflow and SQLite reference](atomic-storage-candidate/README.md) · [27/27 Code-node and 29/29 SQLite checks](../../docs/evidence/2026-12-30/seo-atomic-storage-candidate.json). Immutable run-scoped history, six-table rollback and exact commit/replay reconciliation. Independent; no connected PostgreSQL. Native planning rehearsal recorded below.

[Native atomic storage planning rehearsal](../../docs/evidence/2026-12-30/seo-atomic-storage-native-n8n.json): 14/14 isolated checks, 98 terminal assertions; separate hosted 27/27 and 29/29 suites passed. No n8n persistence or PostgreSQL acceptance.
