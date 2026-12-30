# Exact-image restricted runtime validation — 2026-12-30

## Completed verification

The CI experiment built one restricted candidate and used the same local image ID for the scan and all 12 native suites: `sha256:d99c2e9167e95ec6d74c8cc9b1a1e4fc2b4bf3ba2bde7f2c38f9214cebdf88df`. The fail-closed toolchain checks passed on the restricted image, while the original official image was correctly rejected because npm was present. This resolves the prior separate-build identity mismatch and shell-negation gap.

| Verification | Observed result |
|---|---:|
| Native suites | 12/12 |
| Native checks | 170/170 |
| Terminal output assertions | 1,236/1,236 |
| Scanned and tested image identity | 12/12 match |
| Independent evidence regression tests | 12/12 |
| Independent raw artifact reconciliation | Passed |

| Severity | Official 3.7.7 | Restricted |
|---|---:|---:|
| Critical | 0 | 0 |
| High | 6 | 5 |
| Medium | 14 | 11 |
| Low | 3 | 2 |
| Total | 23 | 18 |

The reduction is 21.7% in reported findings on the same scanner/database. The final vulnerability gate deliberately failed: five high-severity findings remain. The original hosted run is marked failure for that reason, not a native compatibility failure. No vulnerability suppression or parser major-version override was applied.

A separate read-only job downloaded the original scan and native artifacts and independently reconciled all 12 suite identities, historical workflow fingerprints, script fingerprints, checked cases, assertion totals, and severity counts. Its 12 positive/negative regression scenarios passed; artifact reconciliation also passed. This verifies the evidence's consistency, not production safety.

- [Hosted exact-image validation](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52727601487)
- [Independent artifact reconciliation](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52729249182)
- [Final machine-readable evidence](evidence/2026-12-30/n8n-exact-image-validation-final.json)
- [Historical progress snapshot](evidence/2026-12-30/n8n-exact-image-validation-progress.json)

## Decision

Compatibility passed for the 12 synthetic suites across projects 30–42; security acceptance failed. No image was pushed or deployed; the official base and existing production workflows remain unchanged. The derived image is not an official distribution, does not support community-package installation/loading, and inherited image layers retain the removed bytes. Next: retain the final gate, investigate compatible upstream parser fixes, and build an explicit exposure/rollback and release-readiness plan before any deployment.
