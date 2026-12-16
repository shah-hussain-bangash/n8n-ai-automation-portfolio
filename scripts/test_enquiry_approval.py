from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4
from enquiry_approval import Approvals, ApprovalDenied


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / 'approvals.sqlite'
        self.store = Approvals(self.path)
        self.snapshot = {'request_id': str(uuid4()), 'crm_record_id': 1, 'draft_version': 1,
                         'draft': 'Synthetic draft only', 'channel': 'fixture-email',
                         'recipient_alias': 'approved-test-alias'}
        self.identifier = self.store.create(self.snapshot, 'test-reviewer', 200, 100)

    def tearDown(self):
        self.folder.cleanup()

    def approve(self):
        self.store.decide(self.identifier, 'test-reviewer', True, 101)

    def test_pending_and_missing_cannot_claim(self):
        for identifier in (self.identifier, str(uuid4())):
            with self.assertRaises(ApprovalDenied):
                self.store.claim(identifier, self.snapshot, 102)

    def test_rejection_cannot_claim_or_be_rewritten(self):
        self.store.decide(self.identifier, 'test-reviewer', False, 101)
        with self.assertRaises(ApprovalDenied):
            self.store.claim(self.identifier, self.snapshot, 102)
        with self.assertRaises(ApprovalDenied):
            self.approve()

    def test_wrong_reviewer_cannot_decide(self):
        with self.assertRaises(ApprovalDenied):
            self.store.decide(self.identifier, 'other-reviewer', True, 101)

    def test_text_boolean_rejected(self):
        with self.assertRaises(ValueError):
            self.store.decide(self.identifier, 'test-reviewer', 'true', 101)

    def test_expiry_boundary_blocks_decision_and_claim(self):
        with self.assertRaises(ApprovalDenied):
            self.store.decide(self.identifier, 'test-reviewer', True, 200)
        self.approve()
        with self.assertRaises(ApprovalDenied):
            self.store.claim(self.identifier, self.snapshot, 200)

    def test_any_snapshot_change_invalidates_prior_approval(self):
        self.approve()
        replacements = {'request_id': str(uuid4()), 'crm_record_id': 2, 'draft_version': 2,
                        'draft': 'Changed draft', 'channel': 'fixture-whatsapp', 'recipient_alias': 'other-alias'}
        for key, value in replacements.items():
            with self.subTest(field=key), self.assertRaises(ApprovalDenied):
                self.store.claim(self.identifier, {**self.snapshot, key: value}, 102)

    def test_one_concurrent_claim_and_durable_replay_denial(self):
        self.approve()
        def claim(_):
            try:
                return Approvals(self.path).claim(self.identifier, self.snapshot, 102)
            except ApprovalDenied:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(claim, range(8)))
        self.assertEqual(sum(result is not None for result in results), 1)
        with self.assertRaises(ApprovalDenied):
            Approvals(self.path).claim(self.identifier, self.snapshot, 103)

    def test_audit_retains_decision_and_claim(self):
        self.approve()
        self.store.claim(self.identifier, self.snapshot, 102)
        events = self.store.events(self.identifier)
        self.assertEqual([event['event'] for event in events], ['created', 'approved', 'claimed'])
        self.assertEqual(events[1]['actor'], 'test-reviewer')


if __name__ == '__main__':
    unittest.main(verbosity=2)
