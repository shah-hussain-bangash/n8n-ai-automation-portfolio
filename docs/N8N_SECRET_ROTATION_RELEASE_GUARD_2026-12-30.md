# Secret rotation and signed release evidence — 2026-12-30

**58/58 checks passed**: 36 local synthetic rotation and evidence cases repeated in CI, plus 22 actual PostgreSQL authentication/session checks. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52748398919) · [Permanent evidence](evidence/2026-12-30/n8n-secret-rotation-release-guard.json).

- Backup key rewrap preserves exact plaintext and scope, requires fresh key material and ID, rejects wrong key and tampering. Old recovery key remains usable with old backup; no key deletion.
- Two distinct ephemeral Ed25519 keys verify signed fixture evidence, image identity, scan completeness/freshness and count reconciliation, controls and native execution. Mutation, wrong signer and unresolved HIGH/CRITICAL/UNKNOWN block eligibility. Evidence digests are structurally validated only.
- PostgreSQL 16.16 disposable lab explicitly enforces TCP SCRAM. Changed password rejects new logins with old credentials; existing connection survives until selectively terminated. New login succeeds, unrelated session and password remain valid, least privilege and data preserved; rollback of a second attempted rotation preserves current password.
- First attempt exposed fixture loopback trust; explicit SCRAM rule corrected that flaw, not production authentication.

**Historical release decision: NO-GO.** Exact restricted image historical scan: 5 HIGH (domutils 2.8.0 and 3.2.2, parse5 7.3.0), 11 MEDIUM, 2 LOW, 0 CRITICAL/UNKNOWN. No fresh scan, compatible full dependency remediation, signed production acceptance or actual vulnerability fix verified. Do not force incompatible major overrides or treat the positive synthetic fixture as deployment authorization.

No actual production secrets, n8n credential rotation, production KMS/vault, live TLS, connected acceptance or deployment. All temporary state removed.
