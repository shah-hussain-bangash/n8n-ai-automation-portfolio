# Native n8n retry and recovery verification — 2026-12-30

**20/20 checks passed:** one inactive round-trip check covering 19 workflows, 19 native executions (including five expected rejections), 171 recorded terminal assertions, 19 full terminal output matches with the local reducer. The 54 local fixture cases and 742 assertions repeated successfully in CI. [Successful run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52744021068) · [Permanent evidence](evidence/2026-12-30/n8n-retry-recovery-native.json).

The first two native attempts failed at execution. Case-level diagnostics identified incorrect case in the Code-node language identifier (`JavaScript` instead of `javaScript`). The corrected metadata and new local static guard preserve the original retry reducer and fixtures.

The pinned n8n 3.7.7 official image ran without network access in temporary SQLite state; import/export preserved inactive workflow configuration and the exact reducer implementation. No external actions or production modifications, temporary state cleaned. The internal runner rehearsal does not constitute production task-runner acceptance. Actual Error Trigger, persistent queues, transactional/concurrent claims, authenticated approvals, provider replay, scheduled retry and runtime security acceptance remain unverified.
