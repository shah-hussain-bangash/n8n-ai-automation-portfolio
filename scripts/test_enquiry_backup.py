"""Synthetic recovery checks; no provider or company database is used."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from uuid import uuid4

from enquiry_approval import ApprovalLedger, deliver
from enquiry_backup import snapshot
from enquiry_delivery import Ledger, submit


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.source = self.root / 'source.sqlite'
        self.ledger = Ledger(self.source)
        self.key = str(uuid4())
        self.body = {'name': 'Synthetic', 'email': 'backup@example.invalid', 'message': 'Test recovery'}
        submit(self.ledger, self.key, self.body, lambda _: (201, {'status': 'created', 'crm_record_id': 42}))

    def backup_restore(self):
        backup, restored = self.root / 'backup.sqlite', self.root / 'restored.sqlite'
        result = snapshot(self.source, backup)
        snapshot(backup, restored, restore=True, expected_sha256=result['sha256'])
        return restored

    def test_online_wal_snapshot_includes_committed_record(self):
        with closing(sqlite3.connect(self.source)) as connection:
            connection.execute('PRAGMA journal_mode=WAL')
            connection.execute("UPDATE requests SET attempts=2 WHERE request_id=?", (self.key,))
            connection.commit()
            backup = self.root / 'backup.sqlite'
            result = snapshot(self.source, backup)
            restored = self.root / 'restored-wal.sqlite'
            snapshot(backup, restored, restore=True, expected_sha256=result['sha256'])
            with self.assertRaisesRegex(RuntimeError, 'quarantined'):
                Ledger(restored)
            self.assertEqual(Ledger(backup).get(self.key)['attempts'], 2)

    def test_accepted_delivery_is_preserved_but_restore_cannot_run(self):
        drafts = ApprovalLedger(self.ledger, {'reviewer'}, {('email', 'test-alias')}, lambda: 100)
        body = {'subject': 'Synthetic', 'body': 'Test', 'channel': 'email', 'recipient_alias': 'test-alias'}
        draft = drafts.stage(self.key, 200, **body)
        drafts.review(draft['draft_id'], draft['fingerprint'], 'reviewer', 'approve')
        deliver(drafts, draft['draft_id'], lambda _: 'fixture-receipt', **body)
        restored = self.backup_restore()
        with closing(sqlite3.connect(restored)) as connection:
            self.assertEqual(connection.execute('SELECT state,provider_receipt FROM outreach_drafts').fetchone(),
                             ('accepted', 'fixture-receipt'))
        with self.assertRaisesRegex(RuntimeError, 'quarantined'):
            Ledger(restored)

    def test_processing_and_unknown_remain_held(self):
        second = str(uuid4())
        self.ledger.claim(second, {**self.body, 'email': 'processing@example.invalid', 'phone': ''})
        restored = self.backup_restore()
        with closing(sqlite3.connect(restored)) as connection:
            self.assertEqual(connection.execute('SELECT state FROM requests WHERE request_id=?', (second,)).fetchone()[0], 'unknown')
        self.assertEqual(self.ledger.get(second)['state'], 'processing')

    def test_stale_backup_cannot_resume_newer_external_work(self):
        backup = self.root / 'backup.sqlite'
        result = snapshot(self.source, backup)
        later = str(uuid4())
        submit(self.ledger, later, {**self.body, 'email': 'later@example.invalid'},
               lambda _: (201, {'status': 'created', 'crm_record_id': 43}))
        restored = self.root / 'restored.sqlite'
        snapshot(backup, restored, restore=True, expected_sha256=result['sha256'])
        with closing(sqlite3.connect(restored)) as connection:
            self.assertEqual(connection.execute('SELECT count(*) FROM requests WHERE request_id=?', (later,)).fetchone()[0], 0)
        with self.assertRaisesRegex(RuntimeError, 'quarantined'):
            Ledger(restored)

    def test_approved_but_unsent_draft_is_held_on_restore(self):
        drafts = ApprovalLedger(self.ledger, {'reviewer'}, {('email', 'test-alias')}, lambda: 100)
        draft = drafts.stage(self.key, 200, subject='Synthetic', body='Test', channel='email', recipient_alias='test-alias')
        drafts.review(draft['draft_id'], draft['fingerprint'], 'reviewer', 'approve')
        restored = self.backup_restore()
        with closing(sqlite3.connect(restored)) as connection:
            self.assertEqual(connection.execute('SELECT state FROM outreach_drafts').fetchone()[0], 'unknown')
        self.assertEqual(drafts.read_draft(draft['draft_id'])['state'], 'approved')

    def test_wrong_checksum_and_existing_destination_rejected(self):
        destination = self.root / 'existing.sqlite'
        destination.write_bytes(b'keep-this-file')
        with self.assertRaises(ValueError):
            snapshot(self.source, destination)
        self.assertEqual(destination.read_bytes(), b'keep-this-file')
        with self.assertRaises(ValueError):
            snapshot(self.source, self.root / 'restore.sqlite', restore=True, expected_sha256='wrong')
        self.assertFalse((self.root / 'restore.sqlite').exists())

    def test_invalid_source_and_same_path_leave_no_snapshot(self):
        for source in (self.source, self.root / 'missing.sqlite'):
            with self.assertRaises(ValueError):
                snapshot(source, source)
        bad = self.root / 'bad.sqlite'
        with self.assertRaises(ValueError):
            snapshot(self.root / 'missing.sqlite', self.root / 'new.sqlite')
        bad.write_bytes(b'not a database')
        with self.assertRaises(sqlite3.DatabaseError):
            snapshot(bad, self.root / 'result.sqlite')
        self.assertFalse((self.root / 'result.sqlite').exists())
        self.assertEqual(list(self.root.glob('.enquiry-snapshot-*')), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
