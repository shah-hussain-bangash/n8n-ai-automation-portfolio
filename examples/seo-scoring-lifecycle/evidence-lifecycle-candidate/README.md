# Inactive SEO evidence-based scoring and lifecycle candidate

Independent Project 35 extension for **SEO - Scoring & Severity + Change Detection**. The prior normalized example accepts supplied category scores; this candidate derives an illustrative score from explicit planned check identities and terminal observations. It is not an original cloud source export or modification.

## Trigger, inputs and steps

Manual fixture trigger → synthetic audit evidence → reconcile score and issue lifecycle. Two synthetic snapshot manifests contain site, policy version, distinct run ID/day, bounded plan and observations. Each check identity is a tuple of fixture site, category, exact reserved HTTPS URL and approved rule. Each observation supplies status pass/fail/unavailable, synthetic evidence ID, and P0–P4 severity only when fail. Missing, unexpected, invalid and conflicting duplicate observations are distinct; duplicates invalidate the check rather than adding penalties.

| Category | Weight |
| --- | ---: |
| Technical | 25 |
| Indexability | 20 |
| On-page | 15 |
| Performance | 15 |
| Search visibility | 10 |
| Content | 10 |
| Conversion evidence | 5 |

Fixed illustrative penalties: P0 40, P1 20, P2 8, P3 3, P4 1. Complete category score is max(0, 100 − sum of unique failed-check penalties); incomplete categories disclose observed penalty and checked/planned counts but no score. Overall score is withheld unless all seven categories are planned and every check has a unique pass/fail observation without rejects; represented weight is always disclosed. A current confirmed P0 or prior P0 without comparable explicit recheck takes precedence over overall numeric score. No high score on partial evidence and no post-score P0 escalation.

## Lifecycle and anomaly outputs

- Compare only distinct ordered snapshot identities under the same policy, with equivalent category plan and no invalid/unexpected responses. A previous failure resolves only on explicit passing observation of the same check with comparable scope; absence, mismatch or unavailable recheck remains not rechecked.
- Existing, worsened, improved and newly observed issues are based on observed prior status/severity. Improvement is not resolution. Reopened requires a supplied validated resolved-history row matching a previous pass and valid first/last/resolution dates. No claim of first-ever occurrence or durable history.
- Score delta requires both complete noncritical scores and equivalent full plans.
- Separate synthetic Search Console property totals require explicit complete fixture status, property, timezone, web scope, finality, bounded and adjacent inclusive 28-day windows before the snapshot dates. Missing/invalid baseline is not comparable; explicit zero prior denominator yields null relative change. Click decline at least 25% and impression decline at least 30% are illustrative review signals. Current poor performance is not itself proof of deterioration.

Output includes score state, category coverage, severity counts, evidence-linked lifecycle, history status and metric review findings. Every output is review-only; no automatic alert, remediation or persistence.

## Setup and verification

Import [workflow.json](workflow.json) into disposable n8n and keep inactive. Manual and Code nodes only; no credentials, schedules, providers, live URLs, database or notifications.

```sh
node test-fixtures.mjs
```

[Recorded verification](../../../docs/evidence/2026-12-30/seo-evidence-lifecycle-candidate.json): 40/40 passing local tests against the exact exported seed and terminal Code-node text using mocked n8n input; workflow SHA-256 retained. Native candidate execution is recorded below; connected acceptance remains pending.

## Limits

All plans, evidence IDs, outcomes, history and provider totals are fictional supplied inputs. Completing the selected fixture does not establish actual website audit coverage, objective SEO score, verified issues, conversion attribution, ranking or traffic uplift. This policy is an illustrative design choice, not an industry benchmark; category weights and penalties require owner acceptance. Real integration needs independent audit-scope validation, source evidence, persisted history/replay and recheck controls, and data provenance. No actual remediation or source change.

## Native n8n rehearsal — 30 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-30/seo-evidence-lifecycle-native-n8n.json) · [Successful hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52703583392). Disposable n8n 2.50.6 passed **13/13 checks**: one inactive original round-trip import and twelve terminal executions with 54 assertions. Eleven temporary variants change only the synthetic seed, preserving exact terminal Code node and graph. Source fingerprint matches the 40 local tests. No provider calls or production changes. Dependency warnings observed; not a security audit.

Reproduce from the repository root with `python3 scripts/check_evidence_lifecycle_runtime.py` in disposable n8n 2.50.6; `--preflight` prepares variants without native execution.
