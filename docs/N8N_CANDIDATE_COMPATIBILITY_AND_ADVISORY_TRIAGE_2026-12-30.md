# n8n 3.7.7 candidate compatibility and advisory triage — 2026-12-30

## Native synthetic execution

The exact previously scanned digest `n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9` passed all 11 additional contract suites (162 native checks and 1,211 terminal assertions). Combined with the earlier raw-report canary, the 12 follow-up suites across projects 30–42 passed 170 native checks and 1,236 assertions. All 11 new workflow hashes, test counts, and assertion counts reconcile exactly to the historical 2.50.6 evidence. Only the version expectation was adapted; the legacy scripts and source workflow exports remain unchanged. Containers used disposable SQLite, no network, no production credentials, and no provider calls. The wider 42-project portfolio was not fully executed on this candidate.

| Suite | Native checks | Assertions |
|---|---:|---:|
| b2b_qualification | 15 | 128 |
| reply_lifecycle | 18 | 173 |
| transfer_planning | 22 | 223 |
| coverage_reporting | 15 | 143 |
| organic_opportunity | 13 | 53 |
| strict_advisory | 14 | 102 |
| raw_performance | 13 | 55 |
| atomic_storage | 14 | 98 |
| crm_cohort | 14 | 136 |
| crawl_coverage | 11 | 46 |
| evidence_lifecycle | 13 | 54 |
| Earlier raw-report canary | 8 | 25 |
| **Total** | **170** | **1,236** |

## Reconciled six high-severity findings

The existing image scan has six rows representing four distinct CVEs across three packages. The dependency provenance process read 1,739 installed manifests without invoking package code, confirming all four affected package-version instances. These are observed direct declared dependencies resolved to package manifests, not a complete call graph or an exploitability determination.

| Package | Installed | Findings | Upstream patched release | Immediate observed parents |
|---|---|---:|---|---|
| domutils | 2.8.0 | 2 | 4.1.0 | css-select 4.3.0 |
| domutils | 3.2.2 | 2 | 4.1.0 | cheerio-select 2.1.0, cheerio 1.1.0, css-select 5.1.0, htmlparser2 8.0.2 and 10.1.0 |
| parse5 | 7.3.0 | 1 | 8.1.1 | cheerio 1.1.0, jsdom 23.0.1, parse5-htmlparser2-tree-adapter 7.1.0, parse5-parser-stream 7.1.2 |
| promzard | 3.0.1 | 1 | None published in reviewed advisory | init-package-json 8.2.5 (bundled npm toolchain) |

Upstream advisory references: [CVE-2026-145164](https://github.com/fb55/domutils/security/advisories/GHSA-67qx-9g9r-35qr), [CVE-2026-145165](https://github.com/fb55/domutils/security/advisories/GHSA-42h4-gpjh-8xhf), [CVE-2026-133245](https://github.com/advisories/GHSA-wp8c-jm64-5g84), [CVE-2026-127109](https://github.com/advisories/GHSA-fc4x-77cm-c82f). The proposed parser fixes cross major versions and fall beyond the observed parents' declared ranges; forced overrides are not an accepted fix without compatibility evidence. The npm toolchain finding requires a supported upstream fix or assessment of a deliberately minimal derived runtime where npm is unnecessary; removal could break community-node installation or other runtime tooling and requires a separate candidate, rescan and regression checks.

## Acceptance decision

**Compatibility for these 12 suites passed; security acceptance failed.** No findings are waived or suppressed. No production deployment, credential access, or dependency mutation was performed. Until a supported fix is verified, restrict untrusted markup and package-install capabilities in any proposed deployment, and assess actual exposure separately.

- [Expanded native rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52724648924)
- [Installed dependency provenance](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52724836647)
- [Permanent machine-readable evidence](evidence/2026-12-30/n8n-candidate-expanded-compatibility.json)
