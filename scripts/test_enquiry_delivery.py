"""Controlled regression checks for durable dispatch and recovery decisions."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event, Lock
import unittest
from uuid import uuid4

from enquiry_delivery import Ledger, marker, normalized, reconcile, submit

BODY = {'name': 'Synthetic', 'email': 'test@example.invalid', 'message': 'Synthetic enquiry'}


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / 'requests.sqlite'
        self.ledger = Ledger(self.path)
        self.key = str(uuid4())

    def tearDown(self):
        self.folder.cleanup()

    def unexpected(self, _body):
        self.fail('A held or cached request was sent again')

    def test_invalid_key_does_not_send(self):
        self.assertEqual(submit(self.ledger, 'not-a-uuid', BODY, self.unexpected)[0], 400)

    def test_simultaneous_same_key_sends_once(self):
        entered, release = Event(), Event()
        count, lock = [], Lock()
        def sender(_body):
            with lock:
                count.append(1)
            entered.set()
            self.assertTrue(release.wait(5))
            return 201, {'status': 'created', 'crm_record_id': 42}
        with ThreadPoolExecutor(max_workers=8) as pool:
            first = pool.submit(submit, self.ledger, self.key, BODY, sender)
            self.assertTrue(entered.wait(5))
            others = [pool.submit(submit, Ledger(self.path), self.key, BODY, sender) for _ in range(7)]
            outcomes = [future.result()[0] for future in others]
            release.set()
            self.assertEqual(first.result()[0], 201)
        self.assertEqual(outcomes, [409] * 7)
        self.assertEqual(len(count), 1)
        replay = submit(Ledger(self.path), self.key, BODY, self.unexpected)[1]
        self.assertTrue(replay['replayed'])
        self.assertEqual(replay['crm_record_id'], 42)

    def test_changed_payload_conflicts_without_send(self):
        submit(self.ledger, self.key, BODY, lambda _body: (201, {'status': 'created', 'crm_record_id': 42}))
        self.assertEqual(submit(self.ledger, self.key, {**BODY, 'message': 'Changed'}, self.unexpected)[0], 409)

    def test_different_key_same_normalized_email_is_held(self):
        self.ledger.claim(self.key, normalized(BODY))
        other = {**BODY, 'email': ' TEST@example.invalid '}
        code, value = submit(Ledger(self.path), str(uuid4()), other, self.unexpected)
        self.assertEqual((code, value['status']), (409, 'email-held'))

    def test_lost_response_remains_unknown_until_positive_evidence(self):
        def lost(_body):
            raise TimeoutError('Controlled response loss')
        self.assertEqual(submit(self.ledger, self.key, BODY, lost)[0], 502)
        self.assertEqual(submit(Ledger(self.path), self.key, BODY, self.unexpected)[1]['status'], 'unknown')
        self.assertEqual(reconcile(self.ledger, self.key, [])['status'], 'unknown')
        wrong = [{'id': 5, 'description': 'Unrelated existing record'}]
        self.assertEqual(reconcile(self.ledger, self.key, wrong)['status'], 'unknown')
        self.assertEqual(submit(self.ledger, str(uuid4()), BODY, self.unexpected)[1]['status'], 'email-held')
        self.assertEqual(reconcile(self.ledger, self.key, [{'id': 5, 'description': marker(self.key)}])['status'], 'reconciled')
        self.assertEqual(submit(Ledger(self.path), self.key, BODY, self.unexpected)[1]['crm_record_id'], 5)

    def test_non_success_response_is_not_blindly_retried(self):
        submit(self.ledger, self.key, BODY, lambda _body: (500, {'error': 'upstream'}))
        self.assertEqual(submit(self.ledger, self.key, BODY, self.unexpected)[1]['status'], 'unknown')

    def test_multiple_matching_records_do_not_clear_hold(self):
        submit(self.ledger, self.key, BODY, lambda _body: (502, {}))
        matches = [{'id': i, 'description': marker(self.key)} for i in [1, 2]]
        self.assertEqual(reconcile(self.ledger, self.key, matches)['status'], 'unknown')

    def test_success_without_valid_crm_id_is_held(self):
        for fields in ({}, {'crm_record_id': None}, {'crm_record_id': True},
                       {'crm_record_id': '42'}, {'crm_record_id': 0}):
            with self.subTest(fields=fields):
                key = str(uuid4())
                body = {**BODY, 'email': f'{key}@example.invalid'}
                code, result = submit(self.ledger, key, body, lambda _: (201, {'status': 'created', **fields}))
                self.assertEqual((code, result['status']), (502, 'unknown'))
                self.assertEqual(submit(self.ledger, key, body, self.unexpected)[0], 409)
                invalid_record = {'id': fields.get('crm_record_id'), 'description': marker(key)}
                self.assertEqual(reconcile(self.ledger, key, [invalid_record])['status'], 'unknown')

    def test_legacy_completed_receipt_is_cached_without_resend(self):
        self.ledger.claim(self.key, normalized(BODY))
        self.ledger.finish(self.key, 'complete', 201, {'status': 'created', 'request_id': self.key})
        code, receipt = submit(self.ledger, self.key, BODY, self.unexpected)
        self.assertEqual(code, 201)
        self.assertTrue(receipt['replayed'])
        self.assertNotIn('crm_record_id', receipt)

    def test_process_exit_after_claim_does_not_allow_retry(self):
        code = "from enquiry_delivery import Ledger,normalized; import sys,json; Ledger(sys.argv[1]).claim(sys.argv[2],normalized(json.loads(sys.argv[3])))"
        subprocess.run([sys.executable, '-c', code, str(self.path), self.key, json.dumps(BODY)],
                       cwd=Path(__file__).parent, check=True)
        result = submit(Ledger(self.path), self.key, BODY, self.unexpected)
        self.assertEqual((result[0], result[1]['status']), (409, 'processing'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
