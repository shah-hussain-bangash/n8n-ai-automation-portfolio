# Strict SEO advisory evidence candidate

Independent, inactive reference candidate for Project 37, exact source workflow **SEO - AI Analysis**. The [source-control review](../../../docs/evidence/2026-12-30/seo-ai-analysis-source-controls.json) identified a permissive JSON response parser and weak output bounds. This design does not reproduce or modify the production source.

## Purpose, trigger and inputs

Manual trigger only. A synthetic seed provides a fixture site, run and request identifier, enable flag, and fictional findings (URL, finding/evidence IDs, code, matching category, P0–P4 severity and evidence state). An optional simulated structured response represents a model envelope. No credentials, external endpoints, production domains or customer data are required.

## Steps

1. Validate bounded synthetic identities, recognized findings, evidence state, fixture URL and unique finding identity.
2. Sort by severity and ID; preserve an independent P0 review queue even if the model omits it.
3. Construct a bounded, allowlisted prompt (20 findings, 16,000 UTF-8 bytes); discard raw input text. Never send a provider request.
4. Validate optional simulated response (24,000 UTF-8 bytes, exact envelope and output keys, at most 20 recommendations). Require matching request reference, finding, evidence, URL, priority and allowed action; reject unknown or duplicate recommendations and invalid confidence/impact/effort.
5. Return structured review status, prompt where applicable, critical review list, omitted findings, and advisory-only recommendations with explicit no-execution/no-publication flags. A valid partial response does not establish completeness.

## Integrations and setup

Import [workflow.json](workflow.json) into isolated n8n with activation off; manually run the built-in fixture. No external integrations, storage writes or website changes are present. To run local tests, install a supported Node.js runtime and run `node test-fixtures.mjs` in this directory.

## Verified evidence

[48/48 local checks](../../../docs/evidence/2026-12-30/seo-strict-advisory-candidate.json) passed on 30 December 2026 (Dubai). Exact Code-node JavaScript executed under mocked n8n input. These checks are distinct from source-predicate reproduction and previous advisory/storage examples. Native verification is now recorded below.

## Limitations and acceptance gates

Scores and impact/effort labels are model self-reports, not verified facts. The fixed synthetic envelope is not a general provider API adapter. Raw data is minimized, not a proof of prompt-injection resistance. Standard JSON parsing cannot detect duplicate JSON object keys. Byte bounds do not replace provider token/cost limits. Request-reference matching is not cryptographic or persisted replay protection. Human-review flags do not implement authenticated approval. Before any connected acceptance, verify trusted evidence provenance, approved model schema and billing, replay/authorization boundaries, audit logging, and connected acceptance in a separate isolated environment. No actual model analysis, production edits, schedule changes, SEO ranking improvement or traffic increase is claimed.

## Native n8n rehearsal

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-strict-advisory-native-n8n.json) · [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52704919755). 14/14 checks (inactive original import plus thirteen executions); 102 terminal assertions in disposable n8n 2.50.6. Exact terminal adapter and fixture fingerprint preserved. No external requests or real model recommendations; installation emitted dependency warnings.
