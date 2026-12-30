# Parser dependency compatibility assessment — 30 December 2026

[Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52752509346) · [Permanent evidence](evidence/2026-12-30/n8n-parser-dependency-compatibility.json)

25/25 local and hosted tests, read-only exact pinned official n8n image (1739 manifests, Node v26.15.1), live npm metadata from nine packages. Three affected physical manifests reconcile with five separate historical severe scan findings. Registry metadata confirms both indicated fixed versions exist, include integrity metadata, and declare compatible Node requirements. No tarballs were downloaded or verified.

| Installed vulnerable package | Resolved parent | Parent range | First supporting stable parent | Eligible under all installed ancestor declarations |
|---|---|---|---|---:|
| domutils 2.8.0 | css-select 4.3.0 | `^2.8.0` | 7.0.0 | 0 |
| domutils 3.2.2 | cheerio-select 2.1.0 | `^3.0.1` | None found | 0 |
| domutils 3.2.2 | cheerio 1.1.0 | `^3.2.2` | None found | 0 |
| domutils 3.2.2 | css-select 5.1.0 | `^3.0.1` | 7.0.0 | 0 |
| domutils 3.2.2 | htmlparser2 10.1.0 | `^3.2.2` | 11.0.0 | 0 |
| domutils 3.2.2 | htmlparser2 8.0.2 | `^3.0.1` | 11.0.0 | 0 |
| parse5 7.3.0 | cheerio 1.1.0 | `^7.3.0` | None found | 0 |
| parse5 7.3.0 | jsdom 23.0.1 | `^7.1.2` | 27.0.1 | 0 |
| parse5 7.3.0 | parse5-htmlparser2-tree-adapter 7.1.0 | `^7.0.0` | 8.0.0 | 0 |
| parse5 7.3.0 | parse5-parser-stream 7.1.2 | `^7.0.0` | 8.0.0 | 0 |

All ten installed declarations match registry metadata. Zero allow the indicated fixed parser directly; zero have a candidate satisfying all immediately resolved ancestor constraints, Node engine and integrity metadata. Non-semver catalog constraints remain manual-review blockers, not proof of incompatibility. No forced package override or modification was performed; upstream coordination and a reproducible full dependency resolution are required. No runtime compatibility, new scan, exploitability determination or vulnerability closure was verified. **Release remains NO-GO.**
