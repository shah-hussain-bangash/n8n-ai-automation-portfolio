# Connected acceptance for LinkedIn publishing

**Status:** Awaiting authorization for named test destinations. The [native n8n restart rehearsal](../../docs/evidence/2026-12-16/linkedin-media-restart.json) used a synthetic image and loopback providers. It passed one approval and one denial across a process restart.

## Test setup

- Use a disposable n8n instance for a copy of the workflow with a manual trigger. Keep scheduled triggers and the unused Telegram entry point disconnected. Run one case at a time.
- Use an isolated Google Sheet tab and a Drive folder containing synthetic image assets only. Enter credentials in n8n and record service names and node versions in the test record.
- Identify a dedicated Telegram test chat, its reviewer, and a LinkedIn test profile or page. Get permission for the named destinations, synthetic test text, expected image, visibility, and cleanup owner before sending. The LinkedIn export currently sets visibility to `PUBLIC`. Confirm the test destination and visibility before running the publishing node.
- Use a unique synthetic row ID for each case. Save the workflow SHA-256 and a local receipt record keyed by row ID and n8n execution ID.

## Scenarios

| Case | Action | Acceptance |
| --- | --- | --- |
| Denial | Reject the synthetic draft in the Telegram test chat. | The workflow records denial, skips the LinkedIn node and leaves the sheet row unposted. |
| Approval and image change | Review image A and the exact draft text in Telegram. After review, replace the Drive file with a visibly different image B, then approve. | The runtime binary passed to LinkedIn matches image A. The post contains the approved text and shows image A. One LinkedIn post reference is recorded and a matching sheet row shows `Posted`. |
| Publish receipt missing | Use the disposable rehearsal with a simulated publisher that omits its post reference. | The workflow writes **Reconciliation Required** to the matching row and stops. The row stays outside scheduled intake while the attempt is investigated. Reconcile the provider history before considering a retry. |

If the initial **Publishing** write fails, verify that the LinkedIn node is skipped. If the final **Posted** write fails after a valid receipt, verify that the row remains **Publishing** and record the post reference from the execution. Rehearse these failure cases with simulated sheet responses.

Use exactly one live publication attempt for the approval case. The denial case sends review messages only, and the missing-receipt case uses a simulated publisher. Telegram and LinkedIn may transform uploaded images, so compare the SHA-256 of the binary at the n8n publishing boundary and visually compare the two provider previews.

## Closeout evidence

| Capture | What to record |
| --- | --- |
| Input and source | Test row ID, workflow SHA-256, runtime version, and provenance of the synthetic image. |
| Approval | n8n execution ID, decision, UTC timestamp, and the approved text and review-image fingerprint. |
| Delivery | LinkedIn node outcome, post reference and confirmed post visibility for the approved case, and evidence that the denial case skipped publication. |
| Writeback | Matching sheet ID and resulting status. Record the prior state if publication or writeback is uncertain. |
| Cleanup | Confirm the designated owner handled the test post and restored the test sheet or marked the row as test data. |

Remove contact details, credentials, private URLs, and signed approval links from anything committed to this public repository. Keep connected acceptance pending until a reviewer verifies the provider receipt and the sheet state for the same test row.
