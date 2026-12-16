"""Real n8n/Odoo integration plus explicit controlled response-loss checks."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import website_crm_demo as demo
from enquiry_delivery import Ledger, marker, reconcile, submit


def main():
    output = demo.ROOT / 'examples/website-enquiry/delivery-verification.json'
    output.unlink(missing_ok=True)
    c = demo.config()
    ledger = Ledger(demo.STATE / 'requests.sqlite')
    results = []
    def body(label):
        return {'name': 'Synthetic delivery rehearsal',
                'email': f'{label}-{uuid4().hex}@example.invalid', 'message': 'Synthetic delivery check'}
    lead, key = body('parallel'), str(uuid4())
    def post(request_id, payload):
        return demo.api(c['form_port'], '/api/enquiry', payload,
                        {'Idempotency-Key': request_id})
    assert demo.api(c['form_port'], '/api/enquiry', lead)[0] == 400
    results.append({'case': 'missing-request-id', 'http': 400})
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: post(key, lead), range(8)))
    records = demo.rows(c, lead['email'])
    assert all(code in (201, 409) for code, _ in replies) and any(code == 201 for code, _ in replies)
    assert len(records) == 1 and marker(key) in records[0]['description']
    record_id = records[0]['id']
    assert all(value['crm_record_id'] == record_id for code, value in replies if code == 201)
    assert ledger.get(key)['attempts'] == 1
    results.append({'case': 'eight-simultaneous-same-key', 'http_codes': [code for code, _ in replies],
                    'crm_records': 1, 'crm_record_id': record_id, 'ledger_delivery_attempts': 1})
    assert post(key, {**lead, 'message': 'Conflicting changed payload'})[0] == 409
    assert 'Conflicting' not in demo.rows(c, lead['email'])[0]['description']
    results.append({'case': 'same-key-changed-payload', 'http': 409, 'crm_unchanged': True})
    # A separate process reopens the ledger; touching the transport would fail.
    code = "from enquiry_delivery import Ledger,submit; import sys,json; forbidden=lambda _: (_ for _ in ()).throw(RuntimeError('Unexpected resend')); print(json.dumps(submit(Ledger(sys.argv[1]),sys.argv[2],json.loads(sys.argv[3]),forbidden)))"
    replay = json.loads(subprocess.check_output([sys.executable, '-c', code, str(ledger.path), key,
                                               json.dumps(lead)], cwd=Path(__file__).parent, text=True))
    assert replay[0] == 201 and replay[1]['replayed'] and replay[1]['crm_record_id'] == record_id
    results.append({'case': 'completed-result-after-process-reopen', 'http': replay[0], 'crm_record_id': record_id, 'transport_called': False})

    lost_lead, lost_key = body('lost-response'), str(uuid4())
    def lose_after_commit(payload):
        response = demo.forward(c, payload)
        assert response[0] == 201
        raise TimeoutError('Controlled loss after real CRM write')
    assert submit(ledger, lost_key, lost_lead, lose_after_commit)[0] == 502
    records = demo.rows(c, lost_lead['email'])
    assert len(records) == 1 and marker(lost_key) in records[0]['description']
    def forbidden(_payload):
        raise AssertionError('Unknown outcome was resent')
    assert submit(Ledger(ledger.path), lost_key, lost_lead, forbidden)[1]['status'] == 'unknown'
    assert submit(ledger, str(uuid4()), lost_lead, forbidden)[1]['status'] == 'email-held'
    results.append({'case': 'controlled-response-loss-after-real-crm-write', 'http': 502,
                    'crm_records': 1, 'same_and_new_key_retry_blocked': True})
    assert reconcile(ledger, lost_key, records)['status'] == 'reconciled'
    confirmed = submit(Ledger(ledger.path), lost_key, lost_lead, forbidden)
    assert confirmed[0] == 200 and confirmed[1]['crm_record_id'] == records[0]['id']
    results.append({'case': 'independent-crm-marker-reconciliation', 'http': 200,
                    'cached_record_id': records[0]['id'], 'transport_called_on_replay': False})

    missing_lead, missing_key = body('no-record'), str(uuid4())
    def lose_before_send(_payload):
        raise TimeoutError('Controlled loss before transport; no CRM request')
    submit(ledger, missing_key, missing_lead, lose_before_send)
    records = demo.rows(c, missing_lead['email'])
    assert records == [] and reconcile(ledger, missing_key, records)['status'] == 'unknown'
    assert submit(ledger, missing_key, missing_lead, forbidden)[1]['status'] == 'unknown'
    results.append({'case': 'absence-does-not-clear-unknown', 'crm_records': 0, 'automatic_retry': False})
    evidence = {'recorded_at': datetime.now(timezone.utc).isoformat(),
                'scope': 'Local gateway durability with actual n8n/Odoo and explicitly injected transport loss',
                'cases': results, 'limits': ['single-host SQLite coordinator',
                    'direct webhook bypass not protected', 'processing after crash requires investigation',
                    'no exactly-once distributed transaction guarantee', 'no live website or outbound delivery']}
    output.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()
