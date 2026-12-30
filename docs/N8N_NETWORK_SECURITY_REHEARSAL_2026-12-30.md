# Network security and TLS rehearsal — 30 December 2026

**Partial verification only — production NO-GO.** The lab uses two internal networks and exact official n8n 3.7.7 with a resolved NGINX and Python client image. No public ports or production changes.

| Hosted run | Checks | Result |
| --- | --- | --- |
| [Initial test](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52732314385) | 7/18 | TLS edge startup failed |
| [Private client](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52732651083) | 10/18 | Trusted HTTPS and missing/wrong edge credentials passed; native workflow route returned unexpected HTTP 200 |
| [Native owner bootstrap](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52732976155) | 6/21 | Owner setup returned HTTP 200 but JSON/session-cookie assertion failed |

All three runs report successful cleanup. [Portfolio integrity check](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52732976195) passed. No run passed the complete test suite. Earlier native workflow HTTP 200 is ambiguous because response data was not established; no assertion of unauthorized data disclosure or a functioning authenticated session. The last bootstrap test did not establish that the owner setup worked.

Verified in at least one run: both networks internal; upstream has no published ports; upstream nonroot capabilities dropped; encryption key readonly file not environment value; native health on backend; native key file loaded; front cannot connect directly to upstream; trusted tls authenticated native health; missing edge credentials denied; invalid edge credentials denied. These are not aggregated into a successful full suite. Certificate trust and hostname negative cases, explicit TLS versions, route/method guards and initialized native identity remain pending because the test failed closed before reaching them.

Next: inspect sanitized response status, content-type, expected JSON envelope and cookie-attribute presence separately; establish native fixture login and anonymous denial before completing TLS negative controls. No production identity, secrets vault, RBAC, TLS or exact-artifact security acceptance. Five HIGH findings remain outstanding.

[Machine-readable evidence](evidence/2026-12-30/n8n-network-security-rehearsal.json) · [Lab](../examples/runtime-network-security/README.md).
