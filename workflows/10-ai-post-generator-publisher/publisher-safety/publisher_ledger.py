"""Synthetic-only transactional publication ledger reference; no network or provider calls."""
from contextlib import contextmanager
import hashlib
import json
import re
import sqlite3

HEX = re.compile(r"^[0-9a-f]{64}$")
ID = re.compile(r"^fixture-[a-z0-9-]{1,80}$")

class Held(ValueError):
    """A request cannot proceed without independent review."""

def intent_digest(intent):
    fields = {"fixtureOnly", "topic_id", "destination", "text", "media_sha256"}
    if not isinstance(intent, dict) or set(intent) != fields or intent["fixtureOnly"] is not True:
        raise Held("invalid fixture intent")
    for k in ("topic_id", "destination"):
        if not isinstance(intent[k], str) or not ID.fullmatch(intent[k]):
            raise Held("fixture identities required")
    if not isinstance(intent["text"], str) or not intent["text"].strip() or len(intent["text"]) > 3000:
        raise Held("invalid draft")
    if not isinstance(intent["media_sha256"], str) or not HEX.fullmatch(intent["media_sha256"]):
        raise Held("invalid media fingerprint")
    canonical = json.dumps(intent, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()

def payload_digest(intent):
    content = {key: intent[key] for key in ("text", "media_sha256")}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()

def validate_approval(approval, digest, now):
    if (not isinstance(approval, dict) or approval.get("fixtureOnly") is not True
        or approval.get("approved") is not True or approval.get("intent_sha256") != digest
        or not isinstance(approval.get("approval_id"), str) or not ID.fullmatch(approval["approval_id"])
        or type(approval.get("expires_at")) is not int or type(now) is not int
        or approval["expires_at"] <= now):
        raise Held("approval missing, changed or expired")

class Ledger:
    def __init__(self, file):
        self.file = str(file)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS publication (
                destination TEXT NOT NULL, topic_id TEXT NOT NULL,
                digest TEXT NOT NULL, payload_digest TEXT NOT NULL, approval_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('reserved','in_flight','acknowledged','uncertain','verified')),
                receipt TEXT UNIQUE, PRIMARY KEY(destination, topic_id), UNIQUE(destination, payload_digest))""")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.file, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def reserve(self, intent, approval, now):
        digest = intent_digest(intent)
        validate_approval(approval, digest, now)
        with self.connect() as db:
            try:
                db.execute("INSERT INTO publication VALUES (?,?,?,?,?,?,NULL)",
                           (intent["destination"], intent["topic_id"], digest, payload_digest(intent), approval["approval_id"], "reserved"))
            except sqlite3.IntegrityError:
                raise Held("duplicate topic, payload or approval reservation") from None
        return digest

    def claim(self, intent, approval, now):
        # Compare-and-set prevents two workers from claiming an existing reservation.
        digest = intent_digest(intent)
        validate_approval(approval, digest, now)
        with self.connect() as db:
            changed = db.execute("""UPDATE publication SET state='in_flight'
                WHERE destination=? AND topic_id=? AND digest=? AND approval_id=? AND state='reserved'""",
                (intent["destination"], intent["topic_id"], digest, approval["approval_id"])).rowcount
            if changed != 1:
                raise Held("reservation missing or already claimed")
        # Advisory marker only: no provider call is made here.
        return digest

    def record_attempt(self, intent, outcome, receipt=None):
        digest = intent_digest(intent)
        if outcome not in ("acknowledged", "uncertain"):
            raise Held("invalid outcome")
        if outcome == "acknowledged":
            if not isinstance(receipt, str) or not ID.fullmatch(receipt):
                raise Held("valid fixture receipt required")
        elif receipt is not None:
            raise Held("uncertain outcome cannot assert a receipt")
        with self.connect() as db:
            try:
                changed = db.execute("""UPDATE publication SET state=?, receipt=?
                    WHERE destination=? AND topic_id=? AND digest=? AND state='in_flight'""",
                    (outcome, receipt, intent["destination"], intent["topic_id"], digest)).rowcount
            except sqlite3.IntegrityError:
                raise Held("receipt already associated with another intent") from None
            if changed != 1:
                raise Held("attempt not in flight")

    def verify_readback(self, intent, observation):
        """A separately supplied fixture observation must bind the exact intent and destination."""
        digest = intent_digest(intent)
        if (not isinstance(observation, dict) or observation.get("fixtureOnly") is not True
            or observation.get("independentReadback") is not True or observation.get("visible") is not True
            or observation.get("destination") != intent["destination"]
            or observation.get("topic_id") != intent["topic_id"]
            or observation.get("intent_sha256") != digest
            or not isinstance(observation.get("receipt"), str) or not ID.fullmatch(observation["receipt"])):
            raise Held("readback not verified")
        receipt = observation["receipt"]
        with self.connect() as db:
            try:
                changed = db.execute("""UPDATE publication SET state='verified', receipt=?
                    WHERE destination=? AND topic_id=? AND digest=?
                      AND (state IN ('in_flight','uncertain') OR (state='acknowledged' AND receipt=?))""",
                    (receipt, intent["destination"], intent["topic_id"], digest, receipt)).rowcount
            except sqlite3.IntegrityError:
                raise Held("receipt already associated with another intent") from None
            if changed != 1:
                raise Held("receipt or attempt state does not match")

    def state(self, intent):
        digest = intent_digest(intent)
        with self.connect() as db:
            row = db.execute("SELECT state FROM publication WHERE destination=? AND topic_id=? AND digest=?",
                             (intent["destination"], intent["topic_id"], digest)).fetchone()
        return row[0] if row else None

