# Native n8n incident notification lifecycle — private fixture

Inactive importable workflow with seven authenticated POST routes: poll, escalate, claim, receive, finish, ack, and history. Each route validates an exact fixture-only input, then uses a fixed parameterized PostgreSQL operation. Five separate role credentials and header secrets are generated only within the disposable lab. Claim outputs necessarily include a short-lived lease token and stable notification ID, accessible only to the notifier; history contains neither. Native execution logging is disabled in the test; actual production secret-handling requires review.

Runs the previous notification schema against an internal network without published ports. The actual native runtime performs enqueue, escalation, lease claim, simulated sink receipt, completion, acknowledgement and history queries. Fictional business records, simulated human acknowledgement, and synthetic time are used. The sink is a local idempotent ledger, not a messaging provider. The workflow is published only in a disposable instance, then unpublished and removed. No automated scheduler or live external recipient is connected.

Five/ten-second escalation thresholds, five-second lease, and three attempts are illustrative. An acknowledged incident remains open until resolved; already queued alerts are historical and may be delivered out of order. Durable local uniqueness does not guarantee exactly-once delivery from a future external provider. Terminal failures require manual review. Production remains unchanged; no security clearance or live provider acceptance. Release remains NO-GO.

## Hosted verification

[Successful run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52917954334) · [Permanent evidence](../../docs/evidence/2026-12-31/n8n-native-incident-notification-lifecycle.json). 337 fixture regressions + 59 native checks = 396/396. Six notices, five unique simulated receipts, one terminal failure and two acknowledgements; exact database history reconciliation, both process restarts, fixture unpublication and cleanup passed. Prior native integration suites were not rerun here.
