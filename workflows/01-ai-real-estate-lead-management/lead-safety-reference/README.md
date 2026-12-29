# Lead qualification and CRM reconciliation reference

Synthetic-only Python/SQLite project supplement. Keeps the existing inactive n8n export unchanged. No model, Odoo, Slack, email, WhatsApp, Power BI or GA4 calls.

```mermaid
flowchart TD
  A["Fixture enquiry"] --> B["Validate identity and permission"]
  B --> C["Deduplicate or hold identity conflict"]
  C --> D["Explicit qualification review"]
  C --> E["Atomic CRM sync claim"]
  E --> F["Independent simulated readback"]
  D --> G["Qualified fixture"]
  F --> H["Confirmed fixture CRM record"]
  G --> I["Verified synthetic won observation"]
  H --> I
  I --> J["Fixture-only reporting"]
```

## Reference policy

- Accept marked fictional enquiries only, using reserved example.invalid addresses and synthetic contact IDs. Normalize email whitespace/case; identical event replays are idempotent, conflicting events or ambiguous identity matches are held. Atomic local constraints prevent concurrent duplicate creation.
- Candidate eligibility uses an explicit contact-permission flag, relevant purchase/investment/partnership intent, known area and timeline. This is an illustrative follow-up-readiness policy, not a production sales quality score, legal consent determination or model classification. It intentionally does not use demographic attributes. Explicit human-review confirmation must bind the exact revision and digest. A material change clears prior qualification.
- A conditional state transition claims CRM synchronization only once per revision. A crash or uncertain attempt remains held until an independently supplied matching fictional readback reconciles it. A later revision retains the same confirmed CRM identity; conflicting identities are rejected.
- A synthetic won record requires confirmed sync, current qualified revision, an independently supplied matching won observation, unique sale reference and exact CRM ID. Acknowledgement, raw enquiry or qualification alone is not a conversion. First recorded source remains unchanged on replay; this is illustrative first-touch labeling, not GA4 attribution.
- The report hard-codes zero production conversions and zero analytics events sent, while counting fixture-only scenarios separately. It is not real lead or conversion performance.
- This local prototype trusts supplied synthetic permission/review/readback and caller identities. Real integration requires secure intake normalization, authenticated approval, consent verification, secure storage and retention, trusted CRM readback, atomic shared claims, deduplication policy, and analytics exclusion. No actual marketing messages, CRM writes or outreach consent inference.

## Reproduce

```sh
python3 test_lead_ledger.py
```

Standard-library Python; each test runs in a disposable SQLite database. Concurrency, replay, CRM state transitions and aggregate fixture reporting are checked. The original n8n workflow, and in particular all notification/Slack paths, remain unchanged and outside this supplemental rehearsal.

## Verified evidence — 29 December 2026

[Permanent evidence](../../../docs/evidence/2026-12-29/lead-safety-reference.json) · [Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52520264322). All 29 cases passed locally and on the hosted runner with matching implementation SHA-256 and case results. Concurrent enquiries produced one local lead and concurrent claims one accepted operation. The fixture won counters never contributed to production conversions or analytics transmissions. No real CRM data or Slack operations.
