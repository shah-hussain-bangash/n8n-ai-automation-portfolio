"""Durable delivery ledger for the synthetic, single-host CRM rehearsal.

The database arbitrates requests across threads/processes. It cannot make a
remote CRM transaction atomic with the local transaction. Unknown outcomes hold
the email until independent evidence confirms the request marker in CRM.
"""
import hashlib
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from uuid import UUID
from enquiry_fields import canonical, crm_description


def request_key(value):
    try:
        return str(UUID(value)) if isinstance(value, str) and str(UUID(value)) == value else None
    except (ValueError, AttributeError):
        return None


def valid_record_id(value):
    return type(value) is int and value > 0


def normalized(body):
    return canonical(body)


def marker(key):
    return f'[rehearsal-request:{key}]'


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS requests (
                    request_id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    email TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('processing','unknown','complete')),
                    response_code INTEGER,
                    response_json TEXT,
                    attempts INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_open_email
                    ON requests(email) WHERE state IN ('processing','unknown');
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='recovery_quarantine'").fetchone():
                raise RuntimeError('Restored ledger is quarantined; reconcile externally before any delivery')
            with db:
                yield db
        finally:
            db.close()

    def get(self, key):
        with self.connect() as db:
            row = db.execute('SELECT * FROM requests WHERE request_id=?', (key,)).fetchone()
            return dict(row) if row else None

    def claim(self, key, body):
        fingerprint = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM requests WHERE request_id=?', (key,)).fetchone()
            if row:
                if row['fingerprint'] != fingerprint:
                    return 'conflict', dict(row)
                return row['state'], dict(row)
            if db.execute("SELECT 1 FROM requests WHERE email=? AND state IN ('processing','unknown')",
                          (body['email'],)).fetchone():
                return 'email-held', None
            db.execute('INSERT INTO requests(request_id,fingerprint,email,state) VALUES(?,?,?,?)',
                       (key, fingerprint, body['email'], 'processing'))
            return 'claimed', None

    def finish(self, key, state, code, response):
        with self.connect() as db:
            db.execute("UPDATE requests SET state=?,response_code=?,response_json=? "
                       "WHERE request_id=? AND state='processing'",
                       (state, code, json.dumps(response), key))

    def confirm(self, key, record_id):
        response = {'status': 'reconciled', 'request_id': key, 'crm_record_id': record_id}
        with self.connect() as db:
            changed = db.execute("UPDATE requests SET state='complete',response_code=200,response_json=? "
                                 "WHERE request_id=? AND state='unknown'",
                                 (json.dumps(response), key)).rowcount
        return changed == 1


def submit(ledger, key, body, sender):
    if not request_key(key):
        return 400, {'error': 'A canonical UUID Idempotency-Key is required'}
    try:
        body = normalized(body)
    except ValueError as error:
        return 400, {'error': str(error)}
    state, row = ledger.claim(key, body)
    if state == 'complete':
        return row['response_code'], {**json.loads(row['response_json']), 'replayed': True}
    if state != 'claimed':
        return 409, {'status': state, 'request_id': key,
                     'message': 'No resend performed. Keep the same request ID and inspect its state.'}
    # This claim is committed before calling a remote service. A crash leaves it
    # processing, never eligible for automatic retry, including after restart.
    try:
        code, result = sender({**body, 'message': crm_description(body) + '\n' + marker(key)})
        if (code in (200, 201) and isinstance(result, dict)
                and result.get('status') in ('created', 'updated')
                and valid_record_id(result.get('crm_record_id'))):
            response = {**result, 'request_id': key}
            ledger.finish(key, 'complete', code, response)
            return code, response
        if code == 400 and result == {'status': 'invalid'}:
            response = {**result, 'request_id': key}
            ledger.finish(key, 'complete', code, response)
            return code, response
    except (OSError, TimeoutError):
        pass
    response = {'status': 'unknown', 'request_id': key,
                'message': 'Delivery unconfirmed. No automatic resend. Reconcile against CRM.'}
    ledger.finish(key, 'unknown', 502, response)
    return 502, response


def reconcile(ledger, key, records):
    row = ledger.get(key)
    if not row or row['state'] != 'unknown':
        return {'status': 'unchanged', 'reason': 'Only an unknown request can be reconciled'}
    # An absence cannot prove that a delayed upstream transaction will not commit.
    # A record count of one alone is insufficient: this request's marker must match.
    if (len(records) != 1 or not valid_record_id(records[0].get('id'))
            or marker(key) not in (records[0].get('description') or '')):
        return {'status': 'unknown', 'reason': 'No unique CRM record with this request marker'}
    return {'status': 'reconciled' if ledger.confirm(key, records[0]['id']) else 'unchanged',
            'request_id': key, 'crm_record_id': records[0]['id']}
