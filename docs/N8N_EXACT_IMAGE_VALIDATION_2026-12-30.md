# Exact-image restricted runtime validation — 2026-12-30

The CI experiment now builds the derivative once, tests fail-closed package-tool removal on both the restricted image (positive control) and unchanged official image (negative control), scans both with the same verified Trivy binary and database, and requires the 12 synthetic suites to report the restricted scan's local image ID. It uses a single GitHub-hosted runner and bounded four-suite concurrency. The scanner and native outputs are retained together, while high/critical findings still fail the final security gate.

At this progress snapshot, both controls passed, scanner execution completed, and native suite testing remained in progress. The separate portfolio integrity gate passed. No final vulnerability counts or native totals are asserted by this snapshot.

- [Implementation commit](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/commit/c168922a458e391c143be8886497246c253f97c4)
- [Hosted exact-image validation](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52727601487)
- [Hosted portfolio gate](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52727601465)
- [Progress snapshot](evidence/2026-12-30/n8n-exact-image-validation-progress.json)

No image is pushed or deployed. This is a CI-only derivative and not an official n8n distribution. Community-package installation/loading remains unavailable, inherited layers retain removed bytes, and production acceptance has not been established.
