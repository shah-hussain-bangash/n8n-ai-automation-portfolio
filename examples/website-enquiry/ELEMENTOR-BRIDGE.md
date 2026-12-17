# Local six-field Elementor JSON bridge

This implements the field-normalization part of the [Pooled Investment form handoff](https://github.com/shah-hussain-bangash/AI-Assisted-Web-Development-Portfolio/tree/main/integrations/pooled-investment). It runs only in the existing disposable local/CI rehearsal. No WordPress plugin is installed, no public form is changed or submitted, and no staging connection is implied.

## Contract

POST JSON to `http://127.0.0.1:18779/api/elementor-enquiry` with the existing UUID `Idempotency-Key` header. Use the inspected flat Elementor field names:

```json
{
  "form_id": "5166235c",
  "form_fields[name]": "Synthetic enquiry",
  "form_fields[email]": "synthetic@example.invalid",
  "form_fields[field_809bbf1]": "+001 555 010 1000",
  "form_fields[field_fddfc31]": "1000000.25",
  "form_fields[field_daf24c2]": "دبي الجنوب",
  "form_fields[message]": "Synthetic staging enquiry"
}
```

All six mapped fields are required. The form ID is a selector, not authentication. A staging clone may have a different ID and must be explicitly configured and tested before use. WordPress hidden metadata such as post ID is not treated as an authentication credential.

- Name, email, phone, area and message remain strings. Email is normalized and restricted to `@example.invalid`.
- Phone remains a string, retaining `+` and leading zeroes. Numeric JSON phone values are rejected.
- Budget is a positive decimal string with up to 12 integer digits and two decimal places, normalized to two decimal places. Exponents, NaN, floats and unsupported currencies are rejected. The adapter's currency is AED.
- Arabic area text is retained. Unknown canonical fields are rejected instead of silently discarded.
- The canonical request fingerprint includes phone, budget, currency and area. Reusing the same key with changed metadata conflicts before delivery.
- User text is escaped for Odoo's HTML description. The gateway's request-marker prefix is reserved and cannot be supplied as enquiry text.

## CRM storage

The existing native Odoo node writes phone into its native `phone` field. Budget, currency and area are retained as labeled JSON metadata in the description alongside the message. This avoids inventing unverified CRM custom fields. A future staging adapter can map these to confirmed structured fields after the actual test CRM schema is inspected.

The original n8n export is unchanged: the bridge supplies its existing `body.phone` and `body.message` expressions. The legacy three-field synthetic browser form remains supported; it is not presented as the richer WordPress form.

## Verify

Start the disposable services and form gateway as described in [README.md](README.md), then run:

```text
python -m unittest discover -s scripts -p 'test_enquiry_*.py' -v
python scripts/website_crm_demo.py verify
python scripts/rehearse_request_delivery.py
python scripts/rehearse_elementor_fields.py
```

The field regression suite checks the mapping, missing fields, decimal validation, phone type, changed-metadata conflicts, literal HTML handling, reserved markers and legacy compatibility. It uses controlled transports where relevant.

The separate [native-service report](elementor-verification.json) checks four cases against actual n8n and Odoo: full-field persistence, cached replay, changed-budget conflict and unexpected-form rejection. CRM values are read independently, including the native phone field and description metadata. These are synthetic local JSON submissions, not public WordPress form submissions.

## Remaining deployment work

An approved WordPress staging copy still needs a server-side forwarding adapter, persistent client request IDs, a deployed gateway with the agreed access policy and durable storage, and the chosen test n8n/CRM credentials. This local endpoint accepts JSON; it is not a replacement for Elementor's WordPress form-processing plugin or an installed Elementor action.

After those targets are identified, run the [staging acceptance plan](../../docs/STAGING-ACCEPTANCE.md). Verify actual WordPress submission, backend actions, field retention, approval and delivery separately. No live activation, message send or production-readiness claim is included here.
