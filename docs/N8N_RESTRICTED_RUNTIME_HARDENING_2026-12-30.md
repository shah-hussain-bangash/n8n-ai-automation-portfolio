# Restricted n8n runtime experiment — 2026-12-30

## Same-run scan results

A disposable derivative built from the pinned official n8n 3.7.7 image removes the bundled npm installation and disables community package installation/loading. The same verified Trivy 0.77.0 binary and advisory DB were used for both scans. No advisory suppressions were configured.

| Severity | Official | Restricted |
|---|---:|---:|
| Critical | 0 | 0 |
| High | 6 | 5 |
| Medium | 14 | 11 |
| Low | 3 | 2 |
| Total | 23 | 18 |

Five fewer findings (21.7%). CVE-2026-127109 in promzard no longer appears in the derivative's visible final-filesystem scan. The four domutils findings and one parse5 finding remain. The scanner job intentionally failed the high/critical gate. The deletion does not erase inherited image layers, patch the advisory upstream, or establish production exploitability.

## Native rehearsal

| Suite | Native checks | Assertions |
|---|---:|---:|
| transfer_planning | 22 | 223 |
| b2b_qualification | 15 | 128 |
| atomic_storage | 14 | 98 |
| strict_advisory | 14 | 102 |
| raw_report | 8 | 25 |
| Total | 73 | 576 |

All five suites passed on independently built instances of the same pinned recipe. The scanned derivative's image ID is `sha256:b747ddeca2e6f04f2c282939bfc33ce593c25de00594249669dccb678984249f`; none of the five native build IDs matches it. Do not interpret the results as proof of exact-image compatibility. The build log shows no npm/npx binary path and the explicit file absence check passed, but the command-v negations do not individually fail closed under shell errexit. A subsequent gate should replace these with explicit assertions.

## Decision

The restricted derivative is not an official n8n distribution; it is intentionally unsuitable for community-node installation. No image was pushed or deployed, the official base and legacy CI are unchanged, and production security acceptance failed. Next: use one built image ID for both scan and native compatibility verification, enforce fail-closed toolchain checks, and extend test coverage. Wait for upstream compatible parser fixes rather than forcing major-version overrides.

[Hosted experiment](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52725685340) · [Machine-readable evidence](evidence/2026-12-30/n8n-restricted-runtime-hardening.json)
