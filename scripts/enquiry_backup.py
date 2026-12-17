"""Offline SQLite snapshots and quarantined restores. No live database replacement."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def snapshot(source, destination, *, restore=False, expected_sha256=None):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or destination.exists():
        raise ValueError('Use a distinct, new destination; existing files are never replaced')
    if not source.is_file():
        raise ValueError('Source database does not exist')
    if restore and (not expected_sha256 or digest(source) != expected_sha256):
        raise ValueError('Restore requires the expected SHA-256 of the backup')
    descriptor, temporary = tempfile.mkstemp(prefix='.enquiry-snapshot-', suffix='.sqlite', dir=destination.parent)
    os.close(descriptor)
    temporary = Path(temporary)
    try:
        with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as origin:
            if not origin.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='requests'").fetchone():
                raise ValueError('Not an enquiry ledger')
            with closing(sqlite3.connect(temporary)) as target:
                origin.backup(target)
                if restore and digest(temporary) != expected_sha256:
                    raise ValueError('Copied snapshot differs from the expected backup checksum')
                if target.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise ValueError('Snapshot integrity check failed')
                if restore:
                    with target:
                        target.execute('CREATE TABLE IF NOT EXISTS recovery_quarantine (reason TEXT NOT NULL)')
                        target.execute('INSERT INTO recovery_quarantine VALUES(?)',
                                       ('Offline restore: reconcile changes since snapshot before enabling delivery',))
                        target.execute("UPDATE requests SET state='unknown' WHERE state='processing'")
                        if target.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='outreach_drafts'").fetchone():
                            target.execute("UPDATE outreach_drafts SET state='unknown' "
                                           "WHERE state IN ('pending','approved','claimed')")
        # Same-directory hard link publishes atomically without replacing a file
        # that another process may have created after the initial check.
        os.link(temporary, destination)
        return {'operation': 'restore' if restore else 'backup', 'sha256': digest(destination),
                'quarantined': restore, 'integrity_check': 'ok'}
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['backup', 'restore'])
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--expected-sha256')
    args = parser.parse_args()
    print(json.dumps(snapshot(args.source, args.destination, restore=args.operation == 'restore',
                              expected_sha256=args.expected_sha256), indent=2))
