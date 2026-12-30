# Rolling admission and overload reference (CI only)

This inactive, non-deployable localhost reference extends the authenticated webhook fixture. It does not connect to n8n or any production service.

## Admission order

1. Bound connection worker slots before reading request bytes; a saturated socket is closed with a best-effort 503 and Retry-After.
2. Existing method, framing, size, HMAC, freshness and strict fictional payload checks.
3. SQLite immediate transaction: prune expired admissions, atomically enforce both configured scopes, persist admitted source/time only. Rate scope is authenticated source, not key ID. No unauthenticated or invalid-payload quota charge.
4. Return 429 with integer Retry-After when either budget is depleted. No receipt is claimed. Valid replays consume quota before replay checking, intentionally.
5. Existing replay store claims the receipt only on admission; this is not a business action. No automatic resend.

Example policy: three valid requests per source and six across all sources in a rolling ten-second window (whole-second clock); two slots in the overload test, four by default in the fixture. These are test settings, not capacity recommendations. Rejected requests do not enlarge admission state. A conservative quota charge may persist if the subsequent receipt transaction fails; this is intentional fail-closed behavior.

Run from the repository root using Python 3:
```sh
python3 -B scripts/test_runtime_rate_limit.py
python3 -B scripts/test_runtime_webhook_ingress.py
```

## Boundaries

No public traffic, credentials, actual customer records, external dispatch or production modifications. SQLite and worker semaphore are single-host references, not multi-instance distributed rate enforcement. The existing three-second socket inactivity timeout is not an absolute request deadline; OS queue/backlog, TLS, edge/WAF protections, connection fairness, slow-client duration, multi-process concurrency, load capacity, recovery from state deletion/reinitialization and operational monitoring require independent design and acceptance. Time uses whole seconds; backward clock movement fails closed while a forward jump can expire admissions. Local state must be privately provisioned and not recreated as an automatic recovery mechanism. The semaphore rejects excess connections, not individual authenticated users. A saturated socket may close without a readable response; no guarantee of a 503 under network overload. The existing runtime dependency release gate remains NO-GO.

## Verification (2026-12-30)

Local and hosted suites: 42/42 admission checks (239 assertions) and 59/59 ingress regression checks (442 assertions). [Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52757815963) · [Permanent evidence](../../docs/evidence/2026-12-30/n8n-runtime-rate-limit.json). Native n8n forwarding is not tested in this phase.

The separate [native integration rehearsal](../runtime-rate-limit-native/README.md) subsequently passed 37/37 native checks with actual PostgreSQL receipt reconciliation. [Permanent evidence](../../docs/evidence/2026-12-30/n8n-runtime-rate-limit-native.json).
