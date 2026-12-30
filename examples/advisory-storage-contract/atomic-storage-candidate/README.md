# Atomic SEO storage candidate

Independent inactive reference for **SEO - Database Storage**, within Project 37. The [source-control review](../../../docs/evidence/2026-12-30/seo-database-storage-source-controls.json) identified an invalid-input item that can flow toward writes and a terminal result that can report all six tables without checking outcomes. This reference is not an original source export or production migration.

## Purpose, trigger and inputs

Manual trigger → seed fictional audit bundle → validate and normalize. Input contains fixture site/run identifiers, fixed .invalid site URL, nullable overall score, bounded issue/keyword/performance arrays and nullable analytics counters. Reject unknown fields, duplicate keys, invalid metric and URL scope. Zero and null remain distinct. Output is a validated write **plan**, intended counts and `persistenceStatus: not_attempted`, or an invalid-input result. No credentials, database nodes, network traffic or schedules.

## Independent SQLite transaction reference

The Python rehearsal invokes the exact local exported Code node for each bundle rather than accepting an arbitrary externally supplied plan. It creates six illustrative tables in disposable memory: websites, seo_runs, seo_issues, keyword_opportunities, pagespeed_results, analytics_snapshots. It uses bounded synthetic input, parameter binding and foreign keys.

1. Open one transaction with all six tables, using site/run scoped keys; store canonical SHA-256 bundle digest.
2. Treat run history as immutable: identical reordered replay verifies existing rows without a write; changed input or mismatched stored rows is conflicting replay, not an overwrite. Issues are scoped by site/run rather than a global issue key (deliberate independent design choice).
3. Compare exact scoped rows and counts before commit and read again after commit. Legitimate empty child sets count as verified.
4. If an injected stage fails, roll back and compare the full prior snapshot. Simulated lost acknowledgement returns unknown; resubmission reconciles existing rows before classifying replay. A matching count alone is not proof of matching contents.

## Setup and integrations

Import [workflow.json](workflow.json) into disposable n8n with activation off; manual execution only produces a plan. With Node.js and Python 3 installed, run:

```sh
node test-fixtures.mjs
python3 rehearse-storage.py
```

No real database credentials are needed. SQLite is an independent local reference, not an n8n database integration.

## Verified evidence

[27/27 Code-node tests and 29/29 actual SQLite tests](../../../docs/evidence/2026-12-30/seo-atomic-storage-candidate.json) passed on 30 December 2026 Dubai time. Includes all six failure injection points and retry, rollback preserving earlier runs, binding of commas/quotes, cross-site/run isolation, conflicting replay, missing or changed stored rows and simulated ambiguous commit. Native planning rehearsal is recorded below.

## Limitations

SQLite is single-process and in-memory. Real PostgreSQL schema, SQL binding, network failure, concurrent writers, lock acquisition and retry, durable crash recovery, privileges, migrations, encryption, monitoring and recommendation storage are not tested. The reference may raise on unexpected infrastructure errors; it is not a production error handler. Historical issue identity does not imply cross-run resolution. No provider traffic or live database writes, and no SEO improvement claimed.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-atomic-storage-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52705988509). 14/14 native checks (inactive import plus thirteen executions), 98 terminal assertions in disposable n8n 2.50.6. The separate 27 Code-node and 29 SQLite tests also passed in CI. Native outputs are plans only; PostgreSQL acceptance remains pending. Dependency warnings noted.
