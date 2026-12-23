# Dubai Property Development — organic social traffic (Phase 1)

**Status: staging, not production.** Recorded 23 December 2026.

A manual n8n workflow prepares LinkedIn and Facebook drafts linking to [DubaiPropertyDevelopment.com](https://dubaipropertydevelopment.com/). Its purpose is to attract genuine visitors through human-approved organic posts, not search-engine optimization, advertising, bots, artificial visits or inflated analytics.

## Import and inspect

Import [workflow.json](workflow.json) into a test n8n instance. Keep it inactive and both HTTP publishing nodes disabled. No credentials or private account identifiers are included. The sample drafts are not approved for publication.

```mermaid
flowchart TD
  A[Manual review run] --> B[Prepare drafts and UTM links]
  B --> C{Exact human approval and valid destination?}
  C -->|No| D[Hold]
  C -->|Yes| E[Channel filter]
  E --> F[LinkedIn publisher disabled]
  E --> G[Facebook publisher disabled]
```

The approval gate matches the exact draft ID, channel, destination and complete post text, and requires a named reviewer and explicit approval. The default code sets publishEnabled to false and has an empty approvals list. Any content or destination change invalidates an existing approval.

## Tracking

| Parameter | Example |
| --- | --- |
| utm_source | linkedin or facebook |
| utm_medium | organic_social |
| utm_campaign | dpd_social_phase1 |
| utm_content | developer-directory-r1 or property-investment-r1 |

Track genuine sessions, engaged sessions and qualified enquiry conversions after launch. No traffic uplift has yet been measured.

## Recorded implementation evidence

| Check | Outcome and scope |
| --- | --- |
| n8n Cloud manual dry run | Completed in 1.738 seconds; two drafts prepared; no posts sent. |
| Local code check: dry-run gate | Blocked publication. |
| Local code check: exact approval | Allowed a hypothetical valid destination when enabled in the code check only. |
| Local code check: changed content | Previous approval no longer matched. |
| Publisher safety | Both HTTP publisher nodes disabled in the export. |
| Live integration | No authenticated publishing test or external post receipt yet. |

These are recorded staging checks, not an independent CI rehearsal or evidence of live social API delivery. The existing portfolio verification suite does not include this example.

## Remaining acceptance work

1. Confirm LinkedIn access is actually granted, then securely configure organization publishing authorization in n8n credentials.
2. Verify Facebook Page authorization and permissions; configure credentials in n8n, never in source control.
3. Confirm supported platform API versions, official organization/Page destinations and authorized publishing permissions.
4. Replace the manual code-based reviewer record with an authenticated approval mechanism and durable approval/post ledger. Add deduplication and uncertain-delivery reconciliation before scheduled runs.
5. Obtain explicit approval for each exact post before any live publishing test. Record delivery receipts and verify campaign attribution; never retry an uncertain post without reconciliation.

No secrets, account identifiers, private infrastructure URLs, application verification links, or private business-verification details are included. No new paid automation service was introduced; use an existing n8n instance or an appropriately configured self-hosted installation.
