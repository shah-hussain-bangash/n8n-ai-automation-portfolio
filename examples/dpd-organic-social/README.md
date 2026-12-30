# Project 25 — Dubai Property Development organic social traffic and campaign measurement

[Main portfolio](../../README.md#projects) · [Execution evidence index](../../docs/evidence/README.md#project-25--dpd-organic-social-traffic-and-campaign-measurement)

**Latest recorded status (26 December 2026): Phases 1–26 documented.** Private daily and weekly GA4 measurement workflows are published; authenticated manual reconciliation and Pinterest measurement succeeded. Dedicated Facebook and Instagram content has been manually published or scheduled, with remaining approved items held by platform limits or media upload requirements. LinkedIn API review remains pending. In Phase 25 the owner approved the existing Zenith Developers Pinterest destination, five exact Pins and their schedules; the public board has been created, with five native uploads verified, owner-approved Business conversion completed, final copy approved, and five future schedules individually confirmed. Public workflow examples are credential-free staging or measurement exports, not enabled production publishers. There is no verified traffic-growth claim.

## Manual draft-review imports

| Workflow | Preview output | Export |
| --- | --- | --- |
| Phase 8 LinkedIn Organic Draft Queue | 7 held LinkedIn items | [JSON](linkedin-organic-draft-queue.json) |
| Phase 10 Pinterest and Instagram Draft Review | 5 Pinterest and 5 Instagram review items | [JSON](pinterest-instagram-draft-review.json) |
| Phase 16 Week Two Draft Review | 11 held Facebook and Instagram items | [JSON](week-two-draft-review.json) |

Import one file and run the **Manual Trigger** in a test workspace. Each workflow has a manual trigger and a single Code node. The examples retain the source logic, draft identifiers, tracked links and approval states. Captions and creative briefs are synthetic. Local execution of the public Code nodes confirmed the expected counts, unique links and held approval states.

## Phase 1 — original staging setup (23 December 2026)

The following initial staging record describes the original draft workflow; later phase entries supersede its initial operational status.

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

## Original Phase 1 staging evidence

| Check | Outcome and scope |
| --- | --- |
| n8n Cloud manual dry run | Completed in 1.738 seconds; two drafts prepared; no posts sent. |
| Local code check: dry-run gate | Blocked publication. |
| Local code check: exact approval | Allowed a hypothetical valid destination when enabled in the code check only. |
| Local code check: changed content | Previous approval no longer matched. |
| Publisher safety | Both HTTP publisher nodes disabled in the export. |
| Live integration at Phase 1 | No authenticated publishing test or external post receipt at that stage. See subsequent phases for manual delivery and authenticated measurement evidence. |

These are recorded staging checks, not an independent CI rehearsal or evidence of live social API delivery. The existing portfolio verification suite does not include this example.

## Manual Facebook publishing fallback (no API credentials)

If the existing Page is accessible in Meta Business Suite but no Page publishing credential is authorized, keep the workflow inactive and both HTTP nodes disabled. Do not modify an unrelated developer app or grant new permissions without the owner's authorization.

1. Execute the existing manual draft-preparation workflow and inspect the Facebook item, including its full text and tracked URL.
2. Verify the intended Page in the business suite and record its identity privately. Obtain explicit approval of the exact post text, destination and intended publication time; approval is invalidated by changes.
3. Check a private publication ledger for the draft ID and exact link before opening the composer. If a matching post exists or delivery is uncertain, hold for reconciliation rather than duplicating it.
4. An authorized Page operator can publish the approved text manually to that Page only. Do not select additional channels, boost the post or create ads.
5. Verify the published Page post and record its permalink, draft ID, reviewer decision and actual publication time in the private ledger. Report campaign traffic in GA4 without generating synthetic visits.

Example campaign URL: `https://dubaipropertydevelopment.com/?utm_source=facebook&utm_medium=organic_social&utm_campaign=dpd_social_phase1&utm_content=property-investment-r1`.

This is an operator runbook, not an implementation of automated publishing or a verified live delivery. The current workflow produces review drafts; the manual outgoing post and receipt recording are separate operator actions. Meta's [Page Feed API](https://developers.facebook.com/docs/graph-api/reference/page/feed/) and [Graph API Explorer guide](https://developers.facebook.com/docs/graph-api/guides/explorer/) describe the eventual authorized API path.

## Dedicated Facebook destination guard

Use a dedicated Dubai Property Development Page rather than a different brand's official Page. The updated importable export requires `dedicatedFacebookPageId` in both the draft preparation node and the independent approval gate. Both values are blank by default and must be set to the same verified Page ID privately in n8n. Never substitute a personal profile, another brand's Page, or a Page that has not been explicitly authorized. Changing the destination requires a fresh approval.

Six local checks passed on the updated export: blank destination by default; dry-run denial; an exact approved fixture destination passes in an isolated enabled-code simulation; an explicitly approved but different fixture destination is denied; publishers remain disabled; workflow remains inactive. These checks use synthetic Page IDs, not live credentials. No live cloud deployment, authorization, or social publishing is implied by the export update.


A subsequent n8n Cloud manual staging run using the configured dedicated destination completed successfully. Two draft items reached the approval gate; both were returned as `BLOCKED_DRY_RUN` with `approved=false`. The Facebook draft carried the expected destination and UTM parameters. Both HTTP publisher nodes remained disabled; no social post was sent. The public export continues to use blank destination configuration and no credentials.

## Week-one Facebook review queue

The private n8n Cloud staging workflow now contains seven organic Facebook review drafts in addition to the retained LinkedIn sample. All seven link to existing site pages and use distinct UTM content IDs; the proposed cadence is one per day after individual human approval. Draft texts and the real destination configuration are kept in the private staging workflow. The public importable example remains a two-draft fixture with blank destination settings.

| Day | Topic | Landing page | utm_content |
| --- | --- | --- | --- |
| 1 | Welcome to Dubai Property Development | [Verified landing page](https://dubaipropertydevelopment.com/) | `fb-w1-welcome-r1` |
| 2 | Research property developers | [Verified landing page](https://dubaipropertydevelopment.com/complete-list-of-developers-in-dubai/) | `fb-w1-developer-directory-r1` |
| 3 | Off-plan or ready? | [Verified landing page](https://dubaipropertydevelopment.com/dubai-off-plan-vs-ready-property/) | `fb-w1-offplan-ready-r1` |
| 4 | Discover Dubai South | [Verified landing page](https://dubaipropertydevelopment.com/dubai-south-apartment-investment/) | `fb-w1-dubai-south-r1` |
| 5 | Browse the property collection | [Verified landing page](https://dubaipropertydevelopment.com/buy-sale-and-invest/) | `fb-w1-property-collection-r1` |
| 6 | Development collaboration | [Verified landing page](https://dubaipropertydevelopment.com/property-development-services-2/) | `fb-w1-development-partnership-r1` |
| 7 | Real estate agency partnerships | [Verified landing page](https://dubaipropertydevelopment.com/real-estate-agency/) | `fb-w1-agency-network-r1` |

Shared parameters: `utm_source=facebook`, `utm_medium=organic_social`, `utm_campaign=dpd_social_phase1`.

**Verified manual run:** eight items (seven Facebook drafts and one retained LinkedIn draft) reached the approval gate, and all eight returned `BLOCKED_DRY_RUN` and `approved=false`. Both publishing nodes were deactivated. No posts or paid promotions were sent, and no traffic uplift is claimed. Local generation checks confirmed the eight-item count, seven unique Facebook URLs, expected destination binding, and all outputs blocked. Publication still requires exact post, destination and timing approval, approved access and delivery reconciliation.

## Week-one social scheduling evidence (23 December 2026)

After explicit owner approval of the exact copy, tracked links, dedicated Page and timing, seven Facebook posts were manually scheduled in Meta Business Suite (not sent by n8n or the API). The Scheduled content list was independently reloaded and all seven campaign IDs and dates were present at 6:00 PM local Dubai time. All seven were public and marked Not currently boosted. No other channel was selected; no ad was created.

| Date | Time | UTM content ID | Delivery state | Paid promotion |
| --- | --- | --- | --- | --- |
| 2026-12-24 | 18:00 GST (14:00 UTC) | `fb-w1-welcome-r1` | Scheduled | Not boosted |
| 2026-12-25 | 18:00 GST (14:00 UTC) | `fb-w1-developer-directory-r1` | Scheduled | Not boosted |
| 2026-12-26 | 18:00 GST (14:00 UTC) | `fb-w1-offplan-ready-r1` | Scheduled | Not boosted |
| 2026-12-27 | 18:00 GST (14:00 UTC) | `fb-w1-dubai-south-r1` | Scheduled | Not boosted |
| 2026-12-28 | 18:00 GST (14:00 UTC) | `fb-w1-property-collection-r1` | Scheduled | Not boosted |
| 2026-12-29 | 18:00 GST (14:00 UTC) | `fb-w1-development-partnership-r1` | Scheduled | Not boosted |
| 2026-12-30 | 18:00 GST (14:00 UTC) | `fb-w1-agency-network-r1` | Scheduled | Not boosted |

The entries are recorded here as scheduled, not published. Actual delivery, public post permalinks and GA4 attribution must be reconciled after the scheduled times; no traffic uplift has been measured. Do not resend scheduled drafts through n8n. The workflow remains inactive with both publishing nodes disabled. Private account identifiers, post IDs, unpublished captions, credentials and screenshots are deliberately excluded.

## Remaining acceptance work

1. Confirm LinkedIn access is actually granted, then securely configure organization publishing authorization in n8n credentials.
2. Verify Facebook Page authorization and permissions; configure credentials in n8n, never in source control.
3. Confirm supported platform API versions, official organization/Page destinations and authorized publishing permissions.
4. Replace the manual code-based reviewer record with an authenticated approval mechanism and durable approval/post ledger. Add deduplication and uncertain-delivery reconciliation before scheduled runs.
5. Obtain explicit approval for each exact post before any live publishing test. Record delivery receipts and verify campaign attribution; never retry an uncertain post without reconciliation.

No secrets, account identifiers, private infrastructure URLs, application verification links, or private business-verification details are included. No new paid automation service was introduced; use an existing n8n instance or an appropriately configured self-hosted installation.


## Phase 5 — campaign measurement (23 December 2026)

A separate [GA4 monitoring workflow](ga4-monitoring.json) has been added; it contains no publishing nodes, analytics write operations, website visit generation, or advertising. The n8n Cloud draft was created and saved, and its scheduler timezone was confirmed as Asia/Dubai. The GA4 OAuth credential is not connected; the monitor is not published/active and no live API execution has been verified.

### Pre-launch control

The correct GA4 property was inspected in Traffic acquisition for 25 November–22 December 2026. Historical Facebook referral rows were present. Filtering by the Phase 1 session campaign returned no matching rows in that period, consistent with the scheduled launch. Actual campaign visits, delivery, and qualified enquiries are not yet verified. No raw traffic counts, private property identifier, credential details, or private workflow URL are included.

### Setup and operations

1. Import the example into n8n. Set the verified numeric GA4 property ID in Build exact UTM report; the placeholder intentionally fails closed.
2. Connect the Google Analytics OAuth2 credential through n8n's credential UI, using only authorized analytics access. Keep credentials out of source control.
3. Run the manual baseline trigger. Confirm the GA4 Data API response is complete, correctly scoped, and has expected headers; investigate API/authentication/quality warnings instead of treating failures as zero.
4. After successful validation, publish the **monitor only**. Its proposed daily cadence is 10 AM Asia/Dubai; the schedule reads the preceding seven complete GA4 property days. GA4 data may still be provisional; reruns overlap, so use date plus post ID as the reconciliation key rather than summing successive reports. GA4 property timezone is returned in report metadata and should be checked.
5. Review execution outputs privately: approved post IDs, daily sessions, engaged sessions, engagement rate and key events. Key events are not necessarily qualified leads. Empty report rows do not prove absence of visits. Investigate unrecognized campaign content IDs, thresholding, sampling and other-row loss.
6. Reconcile the scheduled posts with actual Facebook delivery after launch and GA4 processing. Do not click tracked links to manufacture activity. Facebook reach/link clicks and GA4 sessions measure different things. GA4 cannot independently authenticate each visitor as human.

The read-only Data API request filters `sessionManualSource=facebook`, `sessionManualMedium=organic_social`, `sessionManualCampaignName=dpd_social_phase1` and groups by date and `sessionManualAdContent`. It distinguishes the seven approved IDs from unknown tags. See [GA4 Data API schema](https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema).

Six isolated synthetic code checks passed: missing property refusal, exact campaign filters, empty-row status, unknown-content exclusion, thresholding warning, and incomplete response rejection. These are local fixture checks, not authenticated GA4 responses or part of the portfolio-wide CI suite. The existing publishing workflow and other social destinations were not changed.


## Phase 6 — authenticated measurement and activation (23 December 2026)

This entry supersedes the Phase 5 connection/activation status (the public example remains inactive and credential-free by design).

- Enabled Google Analytics Data API in the existing automation Cloud project, created a dedicated OAuth web client with the exact n8n callback, and connected the credential privately in n8n. Existing app branding, audience and test-user restrictions were left intact.
- Executed the manual baseline in n8n Cloud successfully against the authorized GA4 property. Confirmed report schema, campaign filter and property timezone (Asia/Dubai). No matching campaign rows or data-quality warnings were returned before the scheduled launch. An empty result is not proof of absence of visits or human identity.
- Published the measurement-only workflow after this authenticated execution. Daily trigger: 10 AM Asia/Dubai; rolling seven complete property days. Scheduled executions and post-launch delivery have not yet been observed.
- Google OAuth app remains External/Testing. Analytics refresh-token expiration after seven days is a known operational limitation; reauthorize before expiry or assess an approved internal/production setup. See [Google OAuth refresh-token expiration](https://developers.google.com/identity/protocols/oauth2#expiration).
- No paid promotion, website traffic generation, SEO changes, social publishing or changes to another brand's Page were performed. No credential values, Cloud project IDs, private account details, property IDs, raw analytics values, or private URLs are included here.

The live authenticated baseline is separate evidence from the six earlier isolated synthetic checks. The public example intentionally retains a placeholder property ID and no credentials; it is not itself the live deployment.


## Phase 7 — organization-only OAuth and revalidation (23 December 2026)

This supersedes the External/Testing limitation documented in Phase 6.

- With owner approval, the existing OAuth app was confirmed as Internal (organization-only). No new public audience, extra scopes, Cloud project, or publishing integration was introduced.
- Reauthorized the existing n8n Google Analytics credential under the Internal audience and confirmed its connected state.
- Re-ran the live read-only campaign report successfully. The property timezone and campaign report schema remained correct; no matching campaign rows or data-quality warnings were returned before launch.
- Confirmed the monitoring workflow remains published, with its existing 10 AM Asia/Dubai daily trigger. Actual scheduled execution and post-launch attribution are still unverified.
- Internal authorization removes the seven-day refresh-token expiration condition associated with External/Testing apps; credentials can nevertheless expire or be revoked for other reasons. See [Google OAuth token expiration conditions](https://developers.google.com/identity/protocols/oauth2#expiration). If authorization fails, reconnect privately and revalidate before interpreting report results.

No traffic generation, advertising, social publication, SEO edits, or changes to the publishing workflow were performed. The credential-free public example remains inactive and does not include property/account identifiers, OAuth secrets, private links, or raw traffic metrics.


## Phase 8 — LinkedIn readiness and manual review queue (23 December 2026)

The existing LinkedIn developer application was checked in its Products view. Community Management API Development Tier showed **Review in progress**; company-page API access was not granted or tested. No duplicate application or request, OAuth authorization, additional scopes or LinkedIn publishing was attempted.

A separate private n8n manual-review workflow was created and tested successfully. It generated seven distinct educational and professional drafts, all marked `PENDING_HUMAN_APPROVAL`, `COMMUNITY_MANAGEMENT_REVIEW_PENDING`, and `publishEnabled=false`. The run returned seven items, all held. The workflow contains only a manual trigger and a draft-generation Code node: no schedule, API publishing endpoint, credentials, or outgoing social request. It was saved as an unpublished workflow.

| Topic | UTM content ID |
| --- | --- |
| Introduction | `li-w1-welcome-r1` |
| Developer research | `li-w1-developer-directory-r1` |
| Off-plan vs ready | `li-w1-offplan-ready-r1` |
| Dubai South | `li-w1-dubai-south-r1` |
| Property selection | `li-w1-property-collection-r1` |
| Development partnerships | `li-w1-development-partnership-r1` |
| Agency collaboration | `li-w1-agency-network-r1` |

The draft links use the previously verified landing paths and `utm_source=linkedin`, `utm_medium=organic_social`, `utm_campaign=dpd_social_phase1`. Local checks verified seven distinct tracked URLs and all items held; a live private n8n execution confirmed all seven held statuses. The exact unpublished copy and private workflow URL are excluded from the public repository. The existing Facebook campaign and active GA4 monitoring workflow were left unchanged. No new paid service, SEO edits, advertising, artificial traffic, or publishing occurred.

Next: verify actual API access after LinkedIn completes review, review exact draft copy and destinations with the owner, then configure authorized company-page credentials and durable approval/delivery controls before any API publishing test. Alternatively, use the approved manual posting route if an authorized Page operator is available.


## Phase 9 — automated weekly organic social measurement (23 December 2026)

A separate [weekly GA4 reporting example](ga4-weekly-report.json) has been added. It performs a read-only GA4 Data API request with exact manual campaign and medium filters and an explicit Facebook/LinkedIn source list. The private n8n instance uses the existing authorized Analytics credential; the public export is inactive, contains no credentials, and fails closed until a verified property ID is configured.

The report selects the previous two complete Monday–Sunday property-timezone weeks, compares sessions, engaged sessions, engagement rate and key events by source, and ranks known post IDs and actual GA4 landing paths by current-period sessions. Unknown content tags remain visible in channel totals but are excluded from rankings. LinkedIn draft IDs cannot establish publication; matching LinkedIn rows require independent delivery review. Zero baseline percentage change is null, as are engagement rates when no sessions exist. Warning flags are preserved, and malformed, incomplete, duplicate or wrong-timezone reports fail rather than appear as zero.

The live private workflow executed successfully against the correct GA4 property and returned the expected schema and timezone. Its pre-launch comparison covered 7–13 and 14–20 December 2026, with no matching campaign rows and no reported quality warnings. No raw traffic metrics or account identifiers are published here. Six local checks passed: placeholder failure, empty result status, zero-baseline handling, percentage comparison, unknown-tag exclusion, incomplete response rejection.

The weekly trigger was inspected in n8n (Wednesday at 10 AM, Asia/Dubai) and the measurement-only workflow published after the successful manual test. Wednesday timing provides additional processing time for the preceding complete week; results can still be provisional. Reports are available privately in n8n execution history under its retention policy, not sent to email or external recipients. Actual scheduled executions and post-launch attribution have not yet been observed.

For setup, import the example, set the verified property ID privately, select the authorized Google Analytics OAuth2 credential, verify timezone and schedule, run manually, then publish only after the real query succeeds. Review warnings and reconcile post delivery before interpreting rankings. GA4 attribution is not proof of a unique human; all key events are not necessarily qualified enquiries.

The daily Facebook monitor, inactive LinkedIn review drafts, and scheduled Facebook posts were unchanged. No SEO edits, social publication, paid promotion, or artificial traffic were performed.


## Phase 10 — Pinterest and Instagram preparation (23 December 2026)

The dedicated Dubai Property Development Meta business portfolio was inspected: it has no connected Instagram profiles. Pinterest account ownership and sign-in are not yet verified. No account creation, authorization, connection or modification of the official Zenith brand accounts was performed.

A separate private manual-only draft workflow was created, executed and saved unpublished. It produced ten distinct review items: five Pinterest concepts and five Instagram concepts. Topics are developer due diligence, off-plan vs ready, Dubai South research, property shortlisting and development collaboration. Each item includes a title, proposed caption, visual brief, intended format and unique tracked website destination. It uses the existing verified landing paths, `utm_medium=organic_social`, `utm_campaign=dpd_social_phase1`, platform-specific source and distinct `pin-w1-...` / `ig-w1-...` IDs. For Instagram, the tracked link is intended for an eligible Story link sticker or profile link, rather than assuming a caption URL is clickable.

Local checks verified ten unique links and that all ten items are held. A live n8n manual execution returned ten items, and the output showed each as `DEDICATED_ACCOUNT_UNVERIFIED`, `MEDIA_BRIEF_ONLY`, `PENDING_HUMAN_APPROVAL`, and `publishEnabled=false`. No network/publisher, schedule, credentials or media assets are present; exact unpublished copy and private workflow link are excluded from this repository.

Remaining work: confirm authorized dedicated business accounts, make/approve appropriate original or licensed visual assets, review exact captions and links, approve intended posting dates and destinations, and extend the existing weekly GA4 report to the confirmed additional sources before launch. Do not use the Zenith official account or unsolicited community messages or broadcasts. Existing Facebook/LinkedIn workflows, scheduled posts and GA4 monitors remain unchanged. No SEO changes, paid promotion, artificial traffic or social publication occurred.

## Phase 11 — verified Instagram account and Page connection (23 December 2026)

This supersedes the Instagram-account-unverified portion of Phase 10. The existing dedicated Instagram profile was restored to a professional Business account with the Real Estate category. Optional personal contact information was not added to the public profile. The initial portfolio-add dialog stalled; the alternative Facebook Page linked-account route exposed the actual conflict: the Instagram profile was linked to an older similarly named Page. After the requested switch and owner identity verification, Meta explicitly confirmed the connection to the new dedicated Dubai Property Development Facebook Page. Post-confirmation checks showed both the connected Instagram account in the Page's linked-account settings and the matching Instagram asset in the dedicated business portfolio. No changes were made to the official Zenith Group Page.

The Phase 10 n8n draft-review workflow remains unpublished, with no Instagram publishing credential or API request. No new Meta developer application, ads, SEO changes, artificial traffic, or social posts were created in this phase. The website profile link has not been verified as configured. The existing weekly GA4 monitor remains limited to Facebook and LinkedIn; Instagram and Pinterest are not yet in that report. The professional account and portfolio connection alone do not prove API publishing access or actual website traffic.

Next: prepare and approve original visual assets, exact captions, destinations and posting dates, add the Instagram website link through the supported profile interface when available, and extend the read-only GA4 report to verified Instagram UTM traffic before launch. Keep the draft workflow fail-closed, and use authorized manual Meta Business Suite publishing unless approved API access is subsequently established. Pinterest remains unverified. Never store account IDs, credentials, passkeys, private screenshots or OAuth URLs in this public repository.

## Phase 12 — Instagram Story review and measurement example (23 December 2026)

The private manual draft workflow was re-executed and returned ten items, including five Instagram items, all still held with `PENDING_HUMAN_APPROVAL`, `publishEnabled=false` and the original conservative account/media flags. The earlier Phase 11 Page/portfolio connection is independently verified. Five original 9:16 educational Story graphics were generated and visually inspected. They are illustrative imagery, not photographs of listed properties, with reserved blank areas for real link stickers. A private review package contains exact images, copy, link sticker labels, tracked destinations and proposed publishing dates. No visuals or copy have been published; the package is held pending explicit owner approval. The profile link remains unverified, and link-sticker availability must be checked before posting.

The [weekly GA4 report example](ga4-weekly-report.json) now includes Instagram in the exact channel filter, aggregation and known content-ID ranking, including the five held IDs and the proposed profile tag. Instagram rows trigger a delivery/placement reconciliation warning, not a claim of publishing or genuine human traffic. Five synthetic checks passed: Instagram channel aggregation, known-ID ranking, delivery warning, empty response, incomplete report rejection. This updated credential-free export is inactive. The existing live GA4 weekly monitor has not yet been edited, reauthorized or live-tested with Instagram; the existing daily Facebook monitoring stays unchanged. Before publication, apply and test the revised report privately against the authorized GA4 property and reconfirm a clickable Story link route. Pinterest and LinkedIn API publishing remain pending. No API publishing permissions, website SEO edits, paid promotion or artificial traffic were introduced.

## Phase 13 — live Instagram GA4 weekly measurement and publishing-route check (23 December 2026)

After the owner restored the signed-in n8n session, the existing published weekly measurement workflow was opened. Its date-window and source-filter Code node was revised to include the exact `instagram` source alongside Facebook and LinkedIn, preserving the existing verified property, campaign, medium, GA4 credential and HTTP request. The final aggregation Code node was extended with Instagram totals, the five held Story content IDs and proposed profile-link ID, and an independent delivery/link-placement reconciliation warning. The existing daily Facebook monitor remains unchanged.

A manual live read-only execution succeeded in all nodes. The output contained the three channels, correct Asia/Dubai property timezone and comparison of 7–13 and 14–20 December 2026. It reported `no_report_rows` in those completed pre-launch weeks; this does not establish zero actual visitors or human identity. Following the successful test, the revised measurement-only version was published under the existing Wednesday 10 AM Dubai schedule. Actual future scheduled executions and post-launch attribution remain unverified. No raw metrics, property IDs or credential material are included.

Meta Business Suite's Story composer was opened in the dedicated DPD portfolio. Instagram-only destination selection and date/time scheduling controls were verified, with Facebook deselected. No media was uploaded, no Story was scheduled or published, and the composer could not yet establish clickable link-sticker support without media. Human approval of exact images, copy, UTM links and timing remains mandatory; inspect the link-sticker control before any scheduling and use a supported manual Instagram route if necessary. This is not Instagram API publishing access. The private draft-generation workflow remains held, Meta messaging access was not granted, and no new paid promotion, SEO work, or artificial traffic occurred.

## Phase 14 — approved Instagram campaign: early manual Story publication (23 December 2026)

The owner explicitly approved all five Story graphics, copy, tracked destinations and proposed 24–28 December schedule at 7 PM Dubai time, Instagram only, without paid promotion. Automatic media selection was blocked by the local browser/file transfer boundary, so the owner manually uploaded the first approved artwork and clicked Share. The active Meta Stories list confirmed one Instagram photo Story published 23 December at 5:16 PM as displayed by Meta, with 23 hours remaining. The matching developer-checklist artwork was confirmed in the account's own Story viewer. The image was published earlier than the planned schedule, with no clickable link sticker visible and no confirmed campaign URL placement. The published Story options did not offer an edit control for adding a link. No duplicate publication or removal was performed. Treat this as an untracked manual teaser, not evidence of campaign traffic. Owner decision on keeping or removing/reposting the item and verification of the clickable link route are pending; the remaining four Stories have not been confirmed scheduled. The measurement-only GA4 workflow remains active. No paid promotion, SEO work or artificial traffic was introduced.
### Phase 14 continuation — first tracked Story scheduled (24 December 2026)

After the owner uploaded the approved assets, the Instagram-only Meta Business Suite composer showed five images, including the already published teaser. The main per-media Add link control was disabled, but Edit photo → More stickers → Link exposed the clickable link-sticker form. The approved off-plan/ready destination with exact `ig-w1-offplan-ready-r1` campaign parameters was accepted; the label was shortened to “Compare off-plan vs ready” to fit Meta's 25-character limit. The sticker was positioned in the lower artwork area and verified in preview. The other four images were removed from the temporary unscheduled batch (not from the owner's local files), because the composer has only one date/time per batch. Meta explicitly confirmed successful scheduling, and Planner independently showed the Instagram artwork for Friday 25 December, 7 PM. No Facebook cross-post, paid promotion, actual link click or artificial traffic was generated. Live publication and attribution remain to be verified after the scheduled time. The 23 December teaser remains unchanged; the three remaining approved Stories require separate uploads and per-item dates/links.

### Phase 14 continuation — Dubai South Story scheduled (24 December 2026)

The owner re-uploaded the approved Story assets. The Dubai South apartment research artwork was isolated in the Instagram-only composer and its approved destination `https://dubaipropertydevelopment.com/dubai-south-apartment-investment/?utm_source=instagram&utm_medium=organic_social&utm_campaign=dpd_social_phase1&utm_content=ig-w1-dubai-south-r1` was entered using Edit photo → More stickers → Link, with the label “Explore Dubai South”. The sticker placement and single-artwork preview were verified before scheduling Saturday 26 December 2026 at 7:00 PM Dubai time. Meta displayed its explicit successful-scheduling confirmation; reopening Planner independently showed the matching Instagram artwork at 7:00 PM on 26 December. Publication and post-launch GA4 attribution are not yet verified. Two remaining approved Stories (property shortlist and development collaboration) require separate per-item uploads, link stickers and dates. The first teaser and the already scheduled 25 December Story were unchanged; no Facebook cross-post, paid promotion, SEO work, test visits or artificial traffic were generated.

### Phase 14 continuation — Property Shortlist Story scheduled (24 December 2026)

The owner re-uploaded all five approved assets. The property shortlist artwork alone was retained in the Instagram-only composer. The exact approved destination `https://dubaipropertydevelopment.com/buy-sale-and-invest/?utm_source=instagram&utm_medium=organic_social&utm_campaign=dpd_social_phase1&utm_content=ig-w1-property-shortlist-r1` was entered using Edit photo → More stickers → Link, with the label “Explore property options”. The sticker was placed below the checklist and verified in the final single-image preview. Meta explicitly confirmed successful scheduling for Sunday 27 December 2026 at 7 PM Dubai time; reopening Planner showed the matching Instagram artwork at that date/time. The final development collaboration composer was prepared for 28 December at 7 PM, Instagram only, but no media had yet been attached and no final Story was scheduled. Live publication and attribution remain unverified. No Facebook cross-post, paid promotion, SEO work, test visits or artificial traffic were introduced.

### Phase 14 completion — Development Collaboration Story scheduled (24 December 2026)

The owner re-uploaded the approved artwork batch. The final development collaboration artwork alone was retained in the Instagram-only composer. The exact approved destination `https://dubaipropertydevelopment.com/property-development-services-2/?utm_source=instagram&utm_medium=organic_social&utm_campaign=dpd_social_phase1&utm_content=ig-w1-development-partners-r1` was entered via Edit photo → More stickers → Link. The sticker label was shortened to “Development services” for Meta's 25-character limit; the URL remained unchanged. Its placement and single-artwork preview were checked before scheduling Monday 28 December 2026 at 7 PM Dubai time. Meta explicitly confirmed successful scheduling and a refreshed Planner showed the corresponding Instagram artwork at that date/time alongside the 27 December Story. All four remaining approved Stories have now been scheduled for 25–28 December at 7 PM Dubai time with distinct UTM link stickers. The first Story remains the early, untracked 23 December teaser; no repost was made. All five approved assets have been handled, with the noted first-Story timing/link exception. Actual scheduled publication, live link behavior and attributable human traffic remain pending verification; the existing live n8n/GA4 measurement-only workflow remains active. No Facebook cross-post, paid promotion, SEO work, test visits or artificial traffic were introduced.

## Phase 15 — launch reconciliation and readiness (24 December 2026)

Added [ga4-launch-reconciliation.json](ga4-launch-reconciliation.json), a manual-only inactive, credential-free n8n export. It queries the authorized GA4 property via the same read-only Data API report route and exact campaign/medium and three-source filters as the existing weekly monitor. Its baseline is 17–23 December; the launch window begins 24 December and is capped at 3 January 2027, with the query ending on the last complete Dubai property day. Eleven scheduled IDs (seven Facebook posts and four tracked Instagram Stories) carry their confirmed planning dates and times, not live delivery assertions. The early untracked teaser is separately noted. The report separates pre-scheduled-date attributed sessions, on/after-date rows, unmatched tags including held LinkedIn drafts, and future versus elapsed dates. GA4 date-level data cannot distinguish pre- and post-scheduled-time sessions within a day; verify actual delivery and link placement independently. No report rows do not prove zero traffic; key events are not necessarily qualified enquiries, and attribution does not authenticate human visitors.

Ten isolated code checks passed: unset property failure, 11-ID mapping and inactive/manual-only workflow, pre-launch date handling, matching/pre-date separation, unmatched LinkedIn handling, empty rows, quality warnings, duplicate rejection, incomplete response rejection, and exact launch window/source/campaign/medium filters. These were synthetic fixture checks, not authenticated GA4 executions. The connected browser returned no accessible tabs during this phase; no live n8n or GA4 state was inspected, no current campaign metrics were obtained and the new export was not deployed. The last verified daily Facebook and weekly social monitors were active in Phase 6/13; continued live execution is not verified in this phase. Existing workflows were not modified. The first Facebook post is scheduled for 24 December at 6 PM Dubai time; complete-day post-launch evidence cannot be available before 25 December at the earliest, and can be provisional. Reconcile actual delivery, report processing, and unique campaign IDs before claiming growth. No SEO edits, paid promotion, website visits or artificial traffic were generated.

Setup: import this additional manual-only example, set the verified property ID privately, select the existing Analytics OAuth credential, run once, and confirm the live result before using it. Keep the existing monitoring schedules; no extra production schedule or publishing permission is necessary. Review a full campaign window after the last scheduled Facebook post, with further processing time before making a comparison.


### Phase 15 continuation — authenticated launch reconciliation (24 December 2026)

The owner restored the signed-in n8n workspace. The manual, four-node, read-only launch reconciliation ran successfully against the authorized GA4 property using the existing measurement credential. The complete-day baseline through 23 December returned `no_report_rows`; the eleven confirmed planning IDs were present. This was an authenticated measurement execution, not a traffic-generation or publishing test. The daily and weekly production monitor schedules were preserved. No raw analytics dimensions, metrics, account identifiers, credentials or private execution identifiers are published.

## Phase 16 — week-two approval-gated content preparation (24 December 2026)

Prepared seven Facebook feed drafts and four Instagram Story drafts for 31 December 2026–6 January 2027, each with a distinct UTM content tag, existing campaign and organic-social medium. The private manual preparation workflow executed successfully with all eleven items held for owner approval. Facebook feed and Instagram Story schedules were separated; LinkedIn Community Management API access was still under review and LinkedIn publishing remained held. No publication, automatic engagement, new paid promotion or artificial traffic was performed in this phase.

## Phase 17 — creative readiness and expanded read-only measurement (24 December 2026)

Four original Story graphics were prepared for review. The private manual reconciliation was expanded to 22 known campaign content tags (eleven week-one scheduled planning tags and eleven week-two held tags). The authenticated read-only execution succeeded. Its completed pre-launch baseline was 17–23 December. Week-two tags remained explicitly held and the week-one measurement window was not yet complete. No traffic-growth claim is made from this baseline. Existing scheduled measurement workflows were not replaced or duplicated.

## Phase 18 — owner approval and platform-constrained scheduling (24 December 2026)

The owner explicitly approved all seven week-two Facebook posts and four Instagram Story graphics with the exact captions, links, proposed schedules, and dedicated DPD destinations only. The 31 December Facebook research post was scheduled at 6 PM Dubai time. Meta explicitly confirmed its scheduled state, and the Planner independently displayed the matching post. Paid promotion was declined, Facebook Story cross-posting remained off, and the existing seven week-one Facebook schedules were left unchanged.

The next Facebook composer displayed zero links remaining and explicitly reported that all eight monthly Facebook links had been used; its Schedule control was disabled even with the approved destination, content and date/time entered. The other six week-two Facebook posts are therefore held, not scheduled. No paid subscription, link removal, alternate account, quota workaround, or rescheduled timing was applied. Recheck the platform allowance before submitting the exact approved links; obtain owner confirmation if a timing change becomes necessary.

An Instagram-only Story composer was opened for the four approved graphics. The supported browser file-chooser upload attempt timed out and the browser session lost its active connection. No week-two Story media transfer, link sticker, or schedule receipt was verified. All four remain pending until the exact media can be attached, tracked clickable links verified, and each scheduled time confirmed. No new Story was published. Existing week-one Story schedules were not modified.

Only confirmed delivery state should replace held flags in the private reconciliation. Future scheduled publication, actual link behavior and attributable genuine visitor engagement are separate verification steps. No SEO work, paid promotion, website test visits, artificial traffic or changes to the official Zenith Group account were performed. This public implementation record intentionally excludes credentials, private identifiers and raw analytics data; it does not assert campaign results.


## Phase 19 — verified delivery reconciliation and measurement (26 December 2026)

The existing private authenticated manual read-only GA4 reconciliation successfully ran for the completed-day window ending 25 December. Campaign-attributed report rows were returned. This is preliminary attribution rather than proof of unique human visitors, causality, qualified enquiries, or sustained traffic growth. No raw analytics values are included.

Meta's dedicated Dubai Property Development content views confirmed two Facebook posts published at the approved times, one active Instagram Story published on 25 December, and nine future scheduled items (six Facebook posts including the 31 December post, and three Instagram Stories). A fresh Facebook composer check confirmed zero links remaining and a disabled Schedule button for the exact approved 1 January link. The other six approved Facebook posts remained held; four additional approved Instagram Stories awaited media attachment.

Corrected the existing private manual reconciliation so that all 22 planned content tags distinguish three published items, nine scheduled items, six owner-approved posts held by the monthly Facebook link limit, and four owner-approved Stories pending media upload. Date-stamped delivery observations are not a live publishing API. The updated transformation passed its node execution; after reload a complete authenticated four-node execution passed with the same classification counts, preserving existing credentials, campaign filters, schedules and read-only GA4 operations.

Added [ga4-two-week-reconciliation.json](ga4-two-week-reconciliation.json), an inactive manual-only, credential-free portfolio example derived from the existing public launch reconciliation and the verified Phase 19 delivery logic. It uses a fail-closed property ID placeholder, a complete-day Asia/Dubai window with a 10 January 2027 cap (configured in this example to accommodate the two-week campaign and follow-up), and a fixed 26 December observation date. Local synthetic checks passed for the 22-item state mapping, empty report, approved-unscheduled attribution warnings, pre-date attribution warning, incomplete report rejection, missing property configuration, and inactive/credential-free status. These are fixture checks of the sanitized example, not additional authenticated production executions. Privately refresh actual delivery receipts and set the verified GA4 credential before use; no publishing nodes are included.

## Phase 20 — production schedule and platform readiness verification (26 December 2026)

Reviewed the existing daily Facebook GA4 monitor and confirmed it was published and that its scheduled executions on 24 and 25 December succeeded. Reviewed the weekly organic-social GA4 report: it was published with the Wednesday 10 AM Dubai trigger and two successful manual executions from 23 December. Its next scheduled run was not yet observed. No duplicate monitoring workflows or extra schedules were created.

The dedicated LinkedIn app's Community Management API still displayed Review in progress. No publishing permission was assumed and no new application was submitted. Meta's Instagram-only Story composer was prepared for the first approved week-two graphic. A browser-mediated retrieval of the existing artwork was unavailable; no file, new Story, or link-sticker receipt was verified. The four approved week-two Stories remain pending manual media attachment. An existing scheduled content item was not altered.

## Phase 21 — Pinterest organic channel readiness (26 December 2026)

Reviewed the existing private manual Pinterest and Instagram visual draft workflow and its two successful prior draft-generation executions. Five Pinterest drafts were confirmed with distinct UTM content tags, proposed titles, captions, media briefs and relevant website destinations. Topics include developer verification, off-plan versus ready property, Dubai South research, property shortlist planning and development partnerships. Each draft remained pending human approval with publishing disabled and a dedicated Pinterest account unverified. No Pin was published, no account permission was granted, and this phase did not create a duplicate draft workflow. The owner subsequently provided an existing Zenith Developers Pinterest profile; destination selection remains pending explicit confirmation because the existing official Zenith accounts are separate from the dedicated DPD campaign.

### Operational guardrails and remaining work

- Human approval governs exact creative, caption, URL, destination and schedule; only observed receipts count as delivery.
- Recheck Facebook allowance before submitting the remaining approved tracked posts. Preserve links and avoid paid subscriptions or quota workarounds.
- Attach the original approved Instagram graphics; verify clickable UTM stickers and per-Story schedules before submission.
- Wait for LinkedIn API review and confirm dedicated Pinterest destination before enabling any publishing.
- Review complete-day measurement and independently reconcile attribution and delivery. Use the existing daily and weekly report schedules, without artificial sessions.
- Public evidence excludes credentials, private identifiers and raw analytics. No SEO edits, paid promotion, test visits, artificial traffic, or changes to the official Zenith Group account were performed in Phases 19–21.


## Phase 22 — Pinterest creative and measurement readiness (26 December 2026)

Five original vertical draft Pin graphics were generated and visually reviewed for the five previously prepared topics: developer due diligence, off-plan versus ready homes, Dubai South apartment research, property shortlisting, and development collaboration. Creative uses a consistent navy, champagne and ivory visual direction and illustrative architecture, not evidence of specific available properties or named projects. Proposed captions should identify the imagery as illustrative. All assets and their publication dates remain subject to human approval; no destination account was selected, no Pin was uploaded or published, and no paid promotion was enabled.

Added [ga4-pinterest-draft-measurement.json](ga4-pinterest-draft-measurement.json), a separate inactive credential-free manual example derived from the public GA4 reconciliation. It filters exact Pinterest source, organic-social medium and campaign, maps the five prepared Pinterest UTM tags and warns if report rows appear while all drafts remain held. It fails closed on missing private GA4 property configuration, incomplete responses, unexpected or duplicate rows, and invalid report shape. Seven synthetic checks passed: unique five-ID mapping, empty report, held attribution warning, incomplete and duplicate rejection, placeholder failure, and inactive credential-free state. This example has not been imported or run against live GA4; the existing production monitoring schedules were left unchanged.

A proposed campaign cadence is one Pin per day after owner approval and destination confirmation. No live account authorization, new publishing credential, website visit generation, SEO work or official Zenith account change occurred. No raw analytics, private identifiers, or credentials are included in this public record.


## Phase 23 — authenticated Pinterest draft-stage measurement (26 December 2026)

Confirmed the existing Zenith-branded Pinterest profile is accessible in a signed-in browser context. Account choice for Dubai Property Development campaign publication remains unresolved; the official profile, its boards and its publishing settings were not changed.

Created a separate private manual-only Pinterest measurement workflow by duplicating the existing read-only reconciliation rather than modifying the scheduled production monitors. The new copy retained the authorized GA4 measurement credential and verified property configuration privately. Revised the query to match only the exact Pinterest source, existing organic-social medium and campaign; installed the already tested transformation from [ga4-pinterest-draft-measurement.json](ga4-pinterest-draft-measurement.json). The final Code node's text matched the public example exactly. No public artifact includes the private property, account, workflow, execution or credential identifiers.

An authenticated four-node manual execution succeeded for the complete-day reporting window through 25 December, reporting `no_report_rows` and five held draft content tags. Reloaded the private workflow and independently reran the full execution successfully with the same held-state result. These tests demonstrate working read-only integration, not traffic growth, publishing or proof of unique human visitors. No raw analytics figures are published. The new workflow remains unpublished/manual-only with no publishing nodes, no new automated trigger and no modification to existing production monitoring schedules. All five Pin graphics, captions, links, dates and the destination account require owner approval before publication.

## Phase 24 — early campaign attribution and platform verification (26 December 2026)

Reviewed the existing private two-week reconciliation's latest successful saved n8n execution. The read-only result covered the complete-day baseline beginning 17 December and the launch window through 25 December. Campaign-attributed sessions appeared for Facebook and Instagram, with some engaged sessions and no reported key events. LinkedIn had no attributed sessions in this report. No private figures, account IDs or execution identifiers are included in this public documentation. This was a review of the existing execution, not another data collection run or a new workflow.

Independently rechecked the dedicated DPD Meta account. Its published content list confirmed the two 24–25 December campaign Facebook posts at the approved 6 PM times, both not currently boosted. The Instagram Story displayed as active. The Facebook post table did not provide numeric link-click values, so the early GA4 attribution could not be independently reconciled to platform link clicks. Reported sessions are not verified distinct human visitors, and GA4 daily attribution cannot resolve the order of clicks within a scheduled publication day. No sustained growth or qualified-lead claim is supported. The later schedules and held queue retain their Phase 19 status until individually reverified; no new Story upload or scheduling was performed during this review.

LinkedIn's developer product screen again displayed Community Management API review in progress. No new permissions or publishing actions were taken. Pinterest destination and exact content approval remain outstanding; no official Zenith account was changed. The existing workflows, schedules and credentials were not modified. No new automation, paid promotion, SEO manipulation, artificial visits or test visits were introduced. Recheck on the next complete Dubai property day and compare full campaign windows when available; keep the existing monitoring and approval gates.

## Phase 25 — week-two Instagram asset recovery (in progress, 26 December 2026)

Located a four-image batch saved together on 24 December in the existing campaign's private creative workspace. Cross-checked the candidate source filenames against the same project context and the four existing week-two Instagram schedule identifiers: 31 December, 2 January, 4 January and 6 January, each at 7 PM Dubai time. The owner can retrieve the original batch; the exact visual-to-caption/UTM pairing still requires confirmation in the platform composer before scheduling. No private file identifiers, file-sharing links, credentials or raw analytics are published. No upload, link-sticker placement or new scheduled receipt has occurred; all four items remain approved pending media attachment. The Pinterest destination decision remains outstanding. No new n8n workflows or production changes were made.

### Phase 25 continuation — Pinterest destination confirmed and approval queue prepared (26 December 2026)

The owner explicitly selected the existing Zenith Developers Pinterest account for the DPD campaign, retaining the human approval gate before publication. A signed-in browser check confirmed the matching profile and that its Boards view displayed no existing boards. Proposed a dedicated public property-research board, subject to owner approval. Recovered the five saved creative assets from the Phase 22 batch and prepared an exact owner-review package with titles, descriptions, illustrative-image disclosures, verified previously documented landing paths, unique existing Pinterest UTM content tags and a proposed daily 7:30 PM Asia/Dubai cadence on 27–31 December. The exact captions and dates are proposed approval-stage revisions, not a claim that the prior private n8n draft strings were retrieved verbatim. The five items remain unpublished and unapproved for publication; no board, Pin, schedule, publishing credential or automation was created. No paid promotion or artificial traffic was introduced. Existing measurement workflows and the approved Instagram queue were unchanged. Public documentation omits private media references, account identifiers and raw analytics.

### Phase 25 continuation — approved Pinterest board created (26 December 2026)

The owner approved all five original graphics, exact titles, descriptions, UTM URLs and daily publication dates from 27–31 December at 7:30 PM Dubai time on the existing Zenith Developers account only, without paid promotion. Created the approved [Dubai Property Development | Property Research public board](https://www.pinterest.com/zenithdevelopers/dubai-property-development-property-research/), and Pinterest explicitly displayed its title, public visibility, owner and zero Pins. Opened the native Pin composer, which supports multiple media uploads; title, description, link and board controls are disabled until media is attached. The browser could not retrieve the private saved source graphic, so owner-assisted media attachment is required before scheduling. No image was uploaded, no Pin was scheduled or published, and scheduling capability and timezone remain to be verified once media is present. Existing n8n workflows and monitor schedules remain unchanged; no paid promotion, test visits or artificial traffic were generated. No credentials, private media links or raw analytics are included in this record.

### Phase 25 continuation — five Pinterest uploads verified (26 December 2026)
Owner completed the media upload; the native composer confirmed five stored Pin drafts, the existing Zenith Developers profile and the intended public property-research board. The account menu explicitly identifies the account as Personal and offers conversion to Business. The composer shows immediate Publish and no scheduling control even with More options expanded. No account conversion, publication or schedule was performed; conversion requires owner approval. Exact approved copy and destination URLs must be recovered before scheduling rather than silently substituted. No paid promotion, new workflows, artificial traffic or SEO changes were introduced. No private identifiers or raw analytics are included.

### Phase 25 continuation — Pinterest Business conversion verified (26 December 2026)
With explicit owner approval, converted the existing Zenith Developers Personal account to a free Business account. Pinterest stated that profile, content and followers remain unchanged and conversion is reversible. Onboarding used Service provider, UAE, the campaign website, the website traffic objective, Home as the closest available brand focus, and no advertising intent. Verified the same profile URL, five original native drafts and the exact intended public board shown in the composer; the selected draft now offers an enabled Publish at a later date checkbox. No Pin has been scheduled or published because the exact owner-approved copy and UTM destinations have not yet been recovered. No new n8n workflows, paid promotion, artificial traffic or SEO changes were made. No private identifiers or credentials are published.

### Phase 25 continuation — re-finalized Pinterest review package (26 December 2026)
Prepared five exact proposed titles, descriptions and tracked links for final owner approval against the existing uploaded draft graphics. The five content IDs were recovered from the GA4 Pinterest measurement workflow; landing paths reuse those documented for the existing campaign. The exact previously approved copy was unavailable, so the newly finalized descriptions are explicitly held for approval. The link schema remains `utm_source=pinterest`, `utm_medium=organic_social`, `utm_campaign=dpd_social_phase1`. All dates remain as previously approved. No publication, new uploads, additional automation, paid promotion, or artificial visits were made. The proposed copy is in the owner review conversation, not the public record.

| Date | Dubai time | Proposed title | Content ID | Status |
|---|---|---|---|---|
| 2026-12-27 | 19:30 Asia/Dubai | Dubai Property Developer Verification Checklist | `pin-w1-developer-checklist-r1` | Awaiting final copy approval |
| 2026-12-28 | 19:30 Asia/Dubai | Off-Plan vs Ready Property in Dubai: What to Compare | `pin-w1-offplan-ready-r1` | Awaiting final copy approval |
| 2026-12-29 | 19:30 Asia/Dubai | Dubai South Apartment Research Checklist | `pin-w1-dubai-south-r1` | Awaiting final copy approval |
| 2026-12-30 | 19:30 Asia/Dubai | Build Your Dubai Property Shortlist | `pin-w1-property-shortlist-r1` | Awaiting final copy approval |
| 2026-12-31 | 19:30 Asia/Dubai | Dubai Property Development Collaboration: Planning Guide | `pin-w1-development-partners-r1` | Awaiting final copy approval |

### Phase 25 continuation — all five Pinterest schedules confirmed (26 December 2026)
The owner explicitly approved the final five exact titles, descriptions, URLs and dates. Matched each original uploaded graphic in the existing Zenith Developers Business account, populated the approved fields, selected the dedicated [public property research board](https://www.pinterest.com/zenithdevelopers/dubai-property-development-property-research/), used the native future publication control and applied the AI-modified disclosure. Pinterest's confirmation modal and success toast individually confirmed each date below at 07:30 PM. The original draft list reduced from five to zero. The account was configured in UAE and client context is Asia/Dubai; the composer itself provided no separate timezone label. The consolidated list was not independently obtained; all five individual receipts are verified. Future live publication, destination behavior and attributable human traffic must still be checked. No additional media, duplicate Pins, advertising, test visits, new n8n workflows, credentials, SEO changes or artificial traffic were introduced. The existing read-only GA4 reconciliation remains unchanged.

| Date | Displayed time | Title | UTM content | Outcome |
|---|---|---|---|---|
| 2026-12-27 | 19:30 | Dubai Property Developer Verification Checklist | `pin-w1-developer-checklist-r1` | Pinterest scheduling confirmation received |
| 2026-12-28 | 19:30 | Off-Plan vs Ready Property in Dubai: What to Compare | `pin-w1-offplan-ready-r1` | Pinterest scheduling confirmation received |
| 2026-12-29 | 19:30 | Dubai South Apartment Research Checklist | `pin-w1-dubai-south-r1` | Pinterest scheduling confirmation received |
| 2026-12-30 | 19:30 | Build Your Dubai Property Shortlist | `pin-w1-property-shortlist-r1` | Pinterest scheduling confirmation received |
| 2026-12-31 | 19:30 | Dubai Property Development Collaboration: Planning Guide | `pin-w1-development-partners-r1` | Pinterest scheduling confirmation received |

## Phase 26 — schedule-aware Pinterest baseline (26 December 2026)
Updated only the reconciliation Code node in the existing private manual-only Pinterest measurement workflow. Preserved the existing credential, GA4 property, complete-day window, exact source/medium/campaign filters and five approved content IDs. The [credential-free inactive workflow export](ga4-pinterest-draft-measurement.json) now contains the same tested code, recording confirmed schedule dates, intended destinations, pre-schedule/scheduled-day/later attribution, unexpected landing paths, unmatched content IDs and explicit publication-unverified states. It fails closed on schema, timezone, incomplete and duplicate rows. Seven synthetic checks passed and authenticated execution succeeded for a complete pre-launch window; persisted code matched after reopening. No raw GA4 results or private identifiers are published. Scheduled-day data cannot establish whether visits occurred after 19:30; Pinterest did not disclose the timezone in its native confirmation. GA4 key events are not equivalent to verified enquiries. Native Pinterest impressions, outbound clicks, actual publication and live human attribution remain pending post-launch. Recommend manual reconciliation after the first full post-launch day, then after the complete five-Pin window; existing published reporting schedules remain unchanged. No new publishing or automation, paid promotion, SEO changes, test visits or artificial traffic.

## Phase 27 — bounded Pinterest monitoring feasibility (26 December 2026)

Owner authorized one read-only Pinterest GA4 check per day at 10:00 Asia/Dubai (06:00 UTC), 28 December 2026 through 4 January 2027 inclusive, maximum eight scheduled checks. The existing private workflow was inspected and remains manual-only; its approved property and credential were not changed.

The candidate n8n Schedule Trigger rules are `0 10 28-31 12 *` and `0 10 1-4 1 *` with workflow timezone `Asia/Dubai`. n8n's documented cron format has no year or one-time end-date field, so these rules repeat annually if left published. A proposed strict date/time allowlist before the GA4 request passed 13 offline logic cases (eight approved timestamps and five early, late, or wrong-year cases). This guard prevents report requests outside the authorized window, but cannot prevent a future cron-triggered workflow execution from consuming quota. No live trigger was added or enabled, and no GA4 request was made in this phase. A long-running finite Wait alternative is not verified against this cloud plan's timeout behavior.

Deployment is held pending owner selection of a date-guarded cron schedule with a confirmed shutdown step after the eighth execution, or a separately authorized finite scheduling mechanism. Do not publish an indefinitely recurring schedule or expose an unauthenticated webhook. Retain manual reconciliation as the fallback. Actual publication, attribution, and future monitoring executions must be independently verified. No paid services, test website visits, artificial traffic, publishing or SEO changes.

Reference: [n8n Schedule Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/).

### Phase 27 continuation — approved schedule published (26 December 2026)

Owner accepted manual shutdown after the final check. Added only two nodes to the existing private workflow: a two-rule Schedule Trigger and a production-only exact date/time allowlist. Both cron rules were independently visible in the editor, and the workflow timezone was explicitly saved as `Asia/Dubai`. The scheduled branch connects through the guard to the existing request builder; the original manual trigger bypasses the guard. No property, credential, filter, campaign ID, or reconciliation logic was changed.

The exact installed guard passed 14 offline checks (eight authorized production timestamps, five out-of-window timestamps, and one non-production timestamp). A live manually triggered schedule-branch test on 26 December succeeded and stopped before the GA4 request (2.593 s). An authenticated original manual-branch regression succeeded through all four existing nodes (4.013 s). n8n confirmed successful publication and activation of the schedule. The first future scheduled execution is not yet observed.

| Approved dates | Time (Dubai) | Cron rule |
|---|---|---|
| 28–31 December 2026 | 10:00 | `0 10 28-31 12 *` |
| 1–4 January 2027 | 10:00 | `0 10 1-4 1 *` |

**Required shutdown:** On 4 January 2027 after verifying the 10:00 execution, unpublish the workflow in the n8n editor (or deactivate the Schedule Trigger and republish) to prevent annual cron executions. Keep the original manual reporting branch intact. Verify the inactive scheduled state and record sanitized evidence. The date guard prevents out-of-window report requests, but future cron invocations, if not shut down, could still consume execution quota. A delayed run outside 10:00–10:00:59 Dubai is intentionally skipped rather than widened or retried. There are eight planned scheduled checks, not eight verified successes.

The [credential-free export](ga4-pinterest-draft-measurement.json) stays inactive for safe reuse. Actual Pinterest publication and future traffic remain unverified; no paid services, publishing nodes, SEO edits, synthetic website visits or artificial traffic were introduced.

### Repeatable Pinterest schedule and attribution check

The public export passed 14 fixed-clock date-guard cases and five synthetic GA4 report cases. The test covers the Dubai schedule window, manual branch wiring, date-based attribution, landing-page mismatches and malformed reports. [Reproduction and scope](../../docs/evidence/README.md#pinterest-schedule-and-attribution-regression)

### First scheduled Pinterest GA4 run (28 December 2026)

On 28 December 2026 at 10:00:00 Dubai time, the n8n Cloud schedule triggered and succeeded in 3.896 seconds. The execution log shows the schedule, date guard, read-only GA4 request and reconciliation nodes ran. The reconciliation covered 17–27 December 2026 and returned `no_report_rows`. The result verifies scheduled report delivery for that window. Pinterest publication and subsequent campaign traffic still need independent verification. [Sanitized execution evidence](../../docs/evidence/README.md#first-scheduled-pinterest-ga4-run)

### Second scheduled Pinterest GA4 run (29 December 2026)

The daily schedule triggered at 10:00:00 Asia/Dubai (+04:00) and succeeded in 3.37 seconds. The approved-date guard, launch window, GA4 read and reconciliation were recorded in the execution log. The report covered 17–28 December and returned `no_report_rows`. This verifies report delivery, not Pinterest publication or absence of actual traffic. The publication state remains independently unverified. [Sanitized execution evidence](../../docs/evidence/README.md#second-scheduled-pinterest-ga4-run--29-december-2026). Production was unchanged.

### Third scheduled Pinterest GA4 run (30 December 2026)

[Sanitized evidence](../../docs/evidence/2026-12-30/pinterest-third-scheduled-run.json). Triggered 10:00 Dubai; succeeded in 3.159 seconds; 17–29 December window; `no_report_rows`. Pinterest publication remains independently unverified. No changes to production or campaign.
