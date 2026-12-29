# SEO analytics reconciliation reference

Synthetic-only shared reporting reference supporting the existing GA4 and GSC collectors, keyword review and analytical comparison examples. No provider calls, live traffic, rankings, real leads or analytics writes. The inactive n8n exports are unchanged.

```mermaid
flowchart TD
  A["Explicit adjacent complete-day windows"] --> B["GA4 property-level daily rows"]
  A --> C["GSC web search daily rows"]
  A --> D["Reported query-page rows"]
  A --> E["CRM fixture enquiry cohort"]
  B --> F["GA4 trends"]
  C --> G["GSC trends"]
  D --> H["Keyword opportunities for review"]
  E --> I["Separate qualified and won counts"]
  F --> J["Reconciled evidence report"]
  G --> J
  H --> J
  I --> J
```

## Reference contract

- Equal adjacent date windows, maximum 90 days, ending before the supplied fixture as-of day. Provider manifest identifies synthetic site, property, date range, timezone, metric definition and report scope. Every day requires a unique valid row, final/complete coverage flags, and no supplied sampling/thresholding. A successful explicit all-zero daily report is different from no report rows, API error, incomplete or invalid evidence. Relative change is undefined when the prior denominator is zero.
- GA4 total sessions and session-channel Organic Search sessions are kept separate from GSC web search clicks and impressions. They measure different things; equality or attribution is not asserted. Timezone alignment is explicit; compare periods only within the same property and timezone. Daily user counts are not summed.
- Query-page opportunities are advisory: at least 100 impressions and average position up to 10 with zero clicks, CTR between zero and 2% on page one, position greater than 10 through 20, or decline of at least three average positions on an exact observed pair. Unobserved prior rows are not proven ranking losses. Query rows remain reported subsets even with supplied pagination flags; they are not property totals.
- CRM cohort counts use unique fictional enquiries created during the selected current window with explicit qualification and confirmed CRM flags. Synthetic won counts additionally require a unique sale reference. First recorded source labels are reported separately; they are not GA4 session attribution. These are fixture cohort outcomes as supplied, not sales occurring during the window, funnel rates, or measured conversions.
- All timestamps, provider scope, completeness, flags and CRM observations are supplied synthetic input. Actual API pagination, date boundaries, consent/thresholding, source attribution, current CRM stage and property mappings require independent connected verification. No real production conversion or analytics event is emitted. No SEO uplift is claimed.

## Reproduce

```sh
python3 test_seo_reconcile.py
```

Standard-library Python only. Tests use fictional property/site/query/page/lead IDs and fixed synthetic date windows, and cover invalid and incomplete input, arithmetic, opportunity thresholds and separate CRM cohort counts.

## Verified evidence — 29 December 2026

[Permanent report](../../../docs/evidence/2026-12-29/seo-reconciliation-reference.json) · [Successful GitHub Actions run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52521322432). All 32 local and hosted cases passed with matching implementation fingerprint and case outcomes. Fictional GA4 and GSC totals remain separate even with differing timezones; missing/invalid rows never become zero totals. CRM cohort reports are synthetic only, with zero production conversions or analytics transmissions.
