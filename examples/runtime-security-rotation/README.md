# Secret rotation and signed release evidence reference

## Scope

This fixture-only enhancement extends the earlier release gate. It does not replace it, authorize deployment, remediate historical vulnerability findings or verify production compliance.

- Rewrap the previously authenticated AES-256-GCM backup envelope under a fresh key and key ID, with exact backup identity/kind/time preserved. The old envelope is still recoverable with the retained old key. Tampering, wrong key, unchanged key, and cross-backup relabel rejected. No automatic deletion or revocation of recovery keys.
- Verify two distinct Ed25519 public keys corresponding to synthetic security and operations signers over a deterministic serialized evidence payload. Reject scope/image drift, stale or incomplete scans, duplicate/inconsistent findings, HIGH/CRITICAL/UNKNOWN, incomplete native execution, missing controls, mismatched signatures and shared signing keys. Public keys are provided independently by the caller; synthetic generated identities are not real reviewers. Evidence digests are structurally checked, not verified against external artifacts.
- PostgreSQL 16.16 disposable password rotation exercises explicit SCRAM TCP authentication, existing session behavior, scoped session termination, unrelated roles, least privilege and transactional rollback. Old key and password material never persisted or uploaded.

Run `node scripts/test_release_evidence_guard.js` (36 fixture checks) and `python -B scripts/check_runtime_secret_rotation.py` (22 planned PostgreSQL checks) with the pinned image on a disposable Docker host.

## Vulnerability remediation status

The recorded exact restricted image `sha256:d99c2e9167e95ec6d74c8cc9b1a1e4fc2b4bf3ba2bde7f2c38f9214cebdf88df` has five HIGH findings (four domutils instances across two versions and one parse5 instance), 11 MEDIUM, two LOW, zero UNKNOWN/CRITICAL. These are historical scan results, not a fresh scan or assertion about the latest upstream release. The prior upstream manifest review did not verify compatible complete remediation. Do not remove findings or force major dependency overrides merely to pass a gate. Obtain a newly built supported exact artifact, scan it, verify compatibility with all regression suites and independently review all controls before considering release.

No actual n8n credentials, production signing keys, secret manager, KMS, current scan, live connected acceptance or production changes. The historical decision remains NO-GO. The signed positive fixture does not represent release authorization.

## Hosted verification

[58/58 checks passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52748398919) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-secret-rotation-release-guard.json) · [Report](../../docs/N8N_SECRET_ROTATION_RELEASE_GUARD_2026-12-30.md). Initial fixture loopback authentication did not reject wrong password; explicit SCRAM rule corrected the lab, then 22 PostgreSQL tests passed. Historical release remains NO-GO.
