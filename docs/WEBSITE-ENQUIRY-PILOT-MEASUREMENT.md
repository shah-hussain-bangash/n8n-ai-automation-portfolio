# Website-to-Odoo pilot measurement

**Status.** Ready for a team rehearsal with synthetic enquiries. Workplace observations and connected staging sign-off are pending. The scorecard test uses generated data.

Start with the merged [website-to-CRM integration](REAL_ESTATE_LEAD_CASE_STUDY.md#verified-website-to-crm-and-email-rehearsal) and the [staging acceptance plan](STAGING-ACCEPTANCE.md). The pilot measures review and routing effort for one website and one Odoo test queue.

## Before collecting data

- Confirm the operating owner, the dedicated Odoo test queue, and a named reviewer. Agree on the release revision, privacy boundaries, test delivery destination, and success thresholds before the first observation.
- Prepare matched enquiry pairs with similar language and complexity. Let operators use the normal manual path for one and the assisted path for the other. Alternate which path comes first. Use separate test records and a shared anonymous pair ID.
- Start with 10 complete pairs as a practical target agreed with the pilot owner. Record incomplete and unpaired cases. Assess the result in light of sample size, operator familiarity, and the mix of enquiries.
- Verify CRM identity independently. Include one repeated submission, one incomplete input, and one rejected approval in the staging acceptance checklist. Record those fault and negative cases separately from the timing comparison. The repository documents a disposable rehearsal for uncertain delivery and restore.

## Record each observation privately

Use this exact CSV header. Use a non-identifying case ID and record actual observations as integers.

```csv
case_id,mode,outcome,active_seconds,elapsed_seconds,manual_actions,crm_records,rework
```

| Field | Definition |
| --- | --- |
| `case_id` | Anonymous ID shared by the two matched observations. |
| `mode` | `manual` or `assisted`. |
| `outcome` | `complete` after independent confirmation of the CRM handoff, or `incomplete` if the case stops early. |
| `active_seconds` | Time spent by the operator on the case. Pause the active clock during interruptions and waits. |
| `elapsed_seconds` | Wall-clock time from the operator beginning the case to verified CRM receipt or the recorded stop. |
| `manual_actions` | Operator actions using the tally agreed before the pilot. Use the same counting rules in both modes. |
| `crm_records` | Number of CRM records independently verified for this observation, including duplicates. |
| `rework` | Count of corrective operator actions under the agreed counting rules. |

Run the [scorecard](../scripts/summarize_website_enquiry_pilot.py) from the repository root using the private CSV. Set `--evidence-kind synthetic` for rehearsal results.

```sh
python3 scripts/summarize_website_enquiry_pilot.py /path/to/private-observations.csv --evidence-kind authorized-pilot
```

The report includes aggregate counts and paired medians. A positive median paired active-time difference means the assisted workflow saved time on the median pair. Incomplete or unpaired cases remain visible in counts and are excluded from timing comparisons. The evidence label records the operator's declared provenance.

## Evidence to publish after sign-off

Publish approved aggregate values with the observation period, tested revision, pair count, time medians, rework and extra CRM records. Record any test stops, unexplained failures and limitations. Keep contact details, messages, raw CSV, CRM identifiers and reviewer identities private. Attach a redacted staging acceptance summary if the sponsor approves it.

**Verification.** Local synthetic checks covered calculations, incomplete and unpaired cases, extra CRM records, aggregate output, duplicate inputs, invalid durations, and runs with no complete pairs.
