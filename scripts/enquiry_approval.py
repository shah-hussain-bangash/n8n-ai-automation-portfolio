"""Local approval contract; caller identity must come from a trusted backend.

No HTTP endpoint, Slack integration or outbound provider is included.
"""
from contextlib import contextmanager
import hashlib
import json
import sqlite3
from uuid import UUID, uuid4


class ApprovalDenied(ValueError):
    pass


def fingerprint(snapshot):
    fields = {'request_id', 'crm_record_id', 'draft_version', 'draft', 'channel', 'recipient_alias'}
    if not isinstance(snapshot, dict) or set(snapshot) != fields:
        raise ValueError('Supply the exact approval snapshot fields')
    if str(UUID(snapshot['request_id'])) != snapshot['request_id']:
        raise ValueError('Invalid request UUID')
    for key in ('crm_record_id', 'draft_version'):
        if type(snapshot[key]) is not int or snapshot[key] < 1:
            raise ValueError(f'Invalid {key}')
    for key in ('draft', 'channel', 'recipient_alias'):
        if not isinstance(snapshot[key], str) or not snapshot[key].strip() or len(snapshot[key]) > 10000:
            raise ValueError(f'Invalid {key}')
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class Approvals:
    def __init__(self, path):
        self.path = path
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, digest TEXT NOT NULL,
                    reviewer TEXT NOT NULL, expires INTEGER NOT NULL,
                    state TEXT NOT NULL, claim_id TEXT
                );
                CREATE TABLE IF NOT EXISTS approval_events (
                    sequence INTEGER PRIMARY KEY, approval_id TEXT NOT NULL,
                    event TEXT NOT NULL, actor TEXT NOT NULL, occurred_at INTEGER NOT NULL
                );
            ''')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self, snapshot, reviewer, expires, now):
        digest = fingerprint(snapshot)
        if not isinstance(reviewer, str) or not reviewer.strip() or type(expires) is not int or expires <= now:
            raise ValueError('Choose a reviewer and a future expiry')
        identifier = str(uuid4())
        with self.db() as db:
            db.execute('INSERT INTO approvals VALUES(?,?,?,?,?,?,NULL)',
                       (identifier, json.dumps(snapshot), digest, reviewer, expires, 'pending'))
            db.execute('INSERT INTO approval_events(approval_id,event,actor,occurred_at) VALUES(?,?,?,?)',
                       (identifier, 'created', 'trusted-backend', now))
        return identifier

    def decide(self, identifier, reviewer, approved, now):
        if type(approved) is not bool:
            raise ValueError('Decision must be an actual boolean')
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM approvals WHERE id=?', (identifier,)).fetchone()
            if not row or row['reviewer'] != reviewer or row['state'] != 'pending' or now >= row['expires']:
                raise ApprovalDenied('Decision is not authorized for this pending approval')
            state = 'approved' if approved else 'rejected'
            db.execute('UPDATE approvals SET state=? WHERE id=?', (state, identifier))
            db.execute('INSERT INTO approval_events(approval_id,event,actor,occurred_at) VALUES(?,?,?,?)',
                       (identifier, state, reviewer, now))

    def claim(self, identifier, current_snapshot, now):
        digest = fingerprint(current_snapshot)
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM approvals WHERE id=?', (identifier,)).fetchone()
            if not row or row['state'] != 'approved' or now >= row['expires'] or row['digest'] != digest:
                raise ApprovalDenied('No valid unconsumed approval for this exact snapshot')
            claim_id = str(uuid4())
            db.execute("UPDATE approvals SET state='claimed',claim_id=? WHERE id=?", (claim_id, identifier))
            db.execute('INSERT INTO approval_events(approval_id,event,actor,occurred_at) VALUES(?,?,?,?)',
                       (identifier, 'claimed', 'trusted-backend', now))
            return {'approval_id': identifier, 'claim_id': claim_id, 'snapshot_sha256': digest}

    def events(self, identifier):
        with self.db() as db:
            return [dict(row) for row in db.execute('SELECT event,actor,occurred_at FROM approval_events '
                                                    'WHERE approval_id=? ORDER BY sequence', (identifier,))]
