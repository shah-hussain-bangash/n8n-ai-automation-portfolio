# PostgreSQL recovery — 30 December 2026

**14/14 native checks; 36/36 terminal assertions.** [Successful GitHub Actions rehearsal](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52731002892) and [portfolio integrity gate](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52731002825). PostgreSQL 16.16, resolved image `postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93`. Exact official n8n images 2.50.6 and 3.7.7. The earlier corrected SQLite run [also passed](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52730204400).

| Check | Result |
| --- | --- |
| internal network | Passed |
| independent postgres instances non superuser app | Passed |
| baseline inactive workflow and output | Passed |
| baseline encrypted credential and decryption | Passed |
| custom format database backup | Passed |
| truncated archive rejected | Passed |
| clean independent database restore | Passed |
| restored encrypted row matches | Passed |
| restored original key decrypts | Passed |
| restored baseline workflow matches | Passed |
| wrong key cannot export plaintext | Passed |
| candidate forward workflow matches | Passed |
| candidate forward credential decrypts | Passed |
| source and clean restore unchanged | Passed |

Only summary JSON was archived. Both isolated PostgreSQL containers and the internal network were removed successfully. Observed lab elapsed time 97.4s includes setup and cleanup; it is not a production RTO. The PostgreSQL tag was resolved at runtime and its digest recorded; it is not pinned in the workflow across runs. A randomly generated fictional credential was compared in memory and temporary files only, not published. No connected integrations or production data.

**Production decision remains NO-GO:** five HIGH vulnerabilities remain on the prior restricted runtime artifact; production key vault recovery, TLS, PITR, connected acceptance, real RTO/RPO and the exact production deployment artifact remain unverified. The native rehearsal is not proof of those controls.

[Machine-readable evidence](evidence/2026-12-30/n8n-postgresql-recovery.json) · [Lab documentation](../examples/runtime-postgresql-recovery/README.md).
