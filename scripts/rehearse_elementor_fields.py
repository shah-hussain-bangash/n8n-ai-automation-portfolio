"""Verify the local Elementor JSON bridge against actual n8n and Odoo."""
from datetime import datetime, timezone
import html
import json
from uuid import uuid4
import website_crm_demo as demo
from test_enquiry_fields import FORM


def main():
    output = demo.ROOT / 'examples/website-enquiry/elementor-verification.json'
    output.unlink(missing_ok=True)
    c = demo.config()
    email, key = f'elementor-{uuid4().hex}@example.invalid', str(uuid4())
    form = {**FORM, 'form_fields[email]': email}
    def post(payload):
        return demo.api(c['form_port'], '/api/elementor-enquiry', payload, {'Idempotency-Key': key})
    code, response = post(form)
    records = demo.rows(c, email)
    assert code == 201 and len(records) == 1 and records[0]['phone'] == FORM['form_fields[field_809bbf1]']
    record_id = records[0]['id']
    assert type(response.get('crm_record_id')) is int and response['crm_record_id'] == record_id
    description = html.unescape(records[0]['description'])
    assert '"budget_amount": "1000000.25"' in description
    assert '"budget_currency": "AED"' in description
    assert FORM['form_fields[field_daf24c2]'] in description
    cases = [{'case': 'six-fields-through-local-json-bridge', 'http': code, 'crm_records': 1,
              'crm_record_id': record_id,
              'phone_prefix_retained': True, 'exact_budget_retained': True, 'arabic_area_retained': True}]
    code, response = post(form)
    assert code == 201 and response['replayed'] and response['crm_record_id'] == record_id
    assert len(demo.rows(c, email)) == 1
    cases.append({'case': 'same-request-replay', 'http': code, 'crm_records': 1,
                  'crm_record_id': record_id, 'cached': True})
    code, _ = post({**form, 'form_fields[field_fddfc31]': '1000000.26'})
    assert code == 409 and '1000000.26' not in demo.rows(c, email)[0]['description']
    cases.append({'case': 'changed-budget-same-key', 'http': code, 'crm_unchanged': True})
    code, _ = post({**form, 'form_id': 'different-form'})
    assert code == 400 and len(demo.rows(c, email)) == 1
    cases.append({'case': 'unexpected-form', 'http': code, 'crm_unchanged': True})
    result = {'recorded_at': datetime.now(timezone.utc).isoformat(),
              'scope': 'Synthetic local JSON bridge with actual n8n and native Odoo CRM nodes',
              'cases': cases, 'reference_form_id': '5166235c',
              'website_submitted': False, 'wordpress_plugin_installed': False,
              'staging_connection_verified': False,
              'crm_storage': 'Phone in native phone field; exact AED budget and area in labeled description metadata'}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
