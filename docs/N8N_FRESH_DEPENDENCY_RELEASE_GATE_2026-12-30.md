# Fresh runtime dependency scan and release gate — 30 December 2026

[Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52751473371) · [Permanent evidence](evidence/2026-12-30/n8n-fresh-dependency-release-gate.json)

31/31 synthetic tests passed locally and in CI. Both Trivy 0.77.0 image scans completed with OS and language-package targets (four each), no vulnerability suppressions, the same advisory data freshly downloaded at 2026-12-30T12:38:43.21183624Z (updated 2026-12-30T07:18:06.20772929Z), and verified image IDs. The workflow intentionally failed only at the final enforcement step.

| Image | LOW | MEDIUM | HIGH | CRITICAL | UNKNOWN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Restricted rebuilt | 2 | 11 | 5 | 0 | 0 | 18 |
| Upstream latest | 3 | 14 | 6 | 0 | 0 | 23 |

Upstream latest resolved to the already-known n8n 3.7.7 digest. The rebuilt restricted image has a different image ID to the historical compatibility-tested build; no native compatibility claim transfers to that ID. The five historical HIGH finding tuples are still present. Trivy indicates domutils 4.1.0 (both current 2.8.0 and 3.2.2) and parse5 8.1.1 (current 7.3.0) as fixed versions; these are advisory inputs, not verified compatible replacements. The official image also has a promzard HIGH with no fixed version supplied by this report. The restricted build preserves the prior package-tool removal. 

**NO-GO for both.** No forced major override, upgrades, exploitability determination, fresh same-image native suite, live controls, or deployment authorization. Next: assess compatible parent dependency upgrades and image rebuild, rescan and rerun same-image native contracts before acceptance.
