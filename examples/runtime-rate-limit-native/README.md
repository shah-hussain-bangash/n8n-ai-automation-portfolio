# Native rate limiting and receipt integrity (inactive lab)

Composes the exact prior rolling admission/worker-slot reference and authenticated native forwarding adapter using Python cooperative inheritance. Validated HMAC and fictional payload → atomic per-source/global quota → durable delivery claim → private authenticated n8n webhook → restricted PostgreSQL receipt function. A throttled or overloaded request must not be forwarded or claim a receipt; valid duplicate requests consume quota but never resend. Only receipt metadata travels downstream.

The hosted rehearsal uses the existing inactive workflow (`../runtime-webhook-native/workflow.json`), pinned container images, a disposable internal network, freshly generated fixture credentials and independent SQL comparison of every accepted receipt. No new production workflow or production connection. The harness is a dedicated copy of the prior native rehearsal with the client, expected counts and rejected-event check changed to keep the earlier regression unchanged.

The ten-second rolling policy (3 per source, 6 global) and two held connections are deliberate test settings, not capacity guidance. This does not verify a public reverse proxy, TLS, distributed rate control, real production load, prolonged slow-client behavior or a new security scan. Prior dependency release gate remains NO-GO.

## Hosted verification (2026-12-30)

101/101 prior HTTP and admission regression checks (681 assertions), plus 37/37 native checks. 14 acknowledged forwards reconciled exactly with 14 actual PostgreSQL rows; rejected and throttled cases did not add records. The isolated workflow was unpublished and cleanup succeeded. [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52759337328) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-runtime-rate-limit-native.json).
