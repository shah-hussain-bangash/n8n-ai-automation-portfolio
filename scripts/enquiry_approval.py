"""Single-host draft approval and delivery claims for the local CRM rehearsal."""

import hashlib
import json
import time
from uuid import uuid4

from enquiry_delivery import valid_record_id


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


class ApprovalLedger:
    def __init__(self, ledger, reviewers, destinations, clock=time.time):
        self.ledger = ledger
        self.reviewers = frozenset(reviewers)
        self.destinations = frozenset(destinations)
        self.clock = clock
        with self.ledger.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS outreach_drafts (
                    draft_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    crm_record_id INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    state TEXT NOT NULL CHECK (state IN (
                        'pending', 'approved', 'rejected', 'superseded', 'claimed', 'accepted', 'unknown'
                    )),
                    reviewer TEXT,
                    reviewed_at INTEGER,
                    claimed_at INTEGER,
                    provider_receipt TEXT
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS outreach_request ON outreach_drafts(request_id)")

    def payload(self, subject, body, channel, recipient_alias):
        if not all(isinstance(value, str) for value in (subject, body, channel, recipient_alias)):
            raise ValueError("Draft fields must be strings")
        if (channel, recipient_alias) not in self.destinations:
            raise ValueError("Channel and recipient alias are not in the test allowlist")
        if not body.strip():
            raise ValueError("A draft body is required")
        return {"subject": subject, "body": body, "channel": channel, "recipient_alias": recipient_alias}

    @staticmethod
    def manifest(draft_id, request_id, crm_record_id, expires_at, payload):
        return {"draft_id": draft_id, "request_id": request_id, "crm_record_id": crm_record_id,
                "expires_at": expires_at, **payload}

    @staticmethod
    def get_row(db, draft_id):
        row = db.execute("SELECT * FROM outreach_drafts WHERE draft_id=?", (draft_id,)).fetchone()
        if row is None:
            raise ValueError("Draft not found")
        return row

    @classmethod
    def snapshot(cls, row):
        manifest = cls.manifest(row["draft_id"], row["request_id"], row["crm_record_id"],
                                row["expires_at"], json.loads(row["payload"]))
        return {**manifest, "fingerprint": row["fingerprint"], "state": row["state"],
                "reviewer": row["reviewer"], "provider_receipt": row["provider_receipt"]}

    def read_draft(self, draft_id):
        with self.ledger.connect() as db:
            return self.snapshot(self.get_row(db, draft_id))

    def stage(self, request_id, expires_at, **draft):
        payload = self.payload(**draft)
        if type(expires_at) is not int or expires_at <= self.clock():
            raise ValueError("A future approval expiry is required")
        draft_id = str(uuid4())
        with self.ledger.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            request = db.execute("SELECT state,response_code,response_json FROM requests WHERE request_id=?",
                                 (request_id,)).fetchone()
            receipt = json.loads(request["response_json"] or "{}") if request else {}
            record_id = receipt.get("crm_record_id")
            if not request or request["state"] != "complete" or request["response_code"] not in (200, 201) \
                    or not valid_record_id(record_id):
                raise ValueError("A completed CRM request with a verified record ID is required")
            if db.execute("SELECT 1 FROM outreach_drafts WHERE request_id=? "
                          "AND state IN ('claimed','accepted','unknown')", (request_id,)).fetchone():
                raise ValueError("This request already has a held or completed delivery claim")
            description = self.manifest(draft_id, request_id, record_id, expires_at, payload)
            digest = fingerprint(description)
            db.execute("UPDATE outreach_drafts SET state='superseded' "
                       "WHERE request_id=? AND state IN ('pending','approved')", (request_id,))
            db.execute("INSERT INTO outreach_drafts "
                       "(draft_id,request_id,crm_record_id,payload,fingerprint,expires_at,state) "
                       "VALUES (?,?,?,?,?,?,'pending')",
                       (draft_id, request_id, record_id, json.dumps(payload), digest, expires_at))
        return {**description, "fingerprint": digest}

    def review(self, draft_id, reviewed_fingerprint, reviewer, decision):
        if reviewer not in self.reviewers or decision not in ("approve", "reject"):
            raise ValueError("Reviewer or decision is not authorized for the rehearsal")
        now = int(self.clock())
        state = "approved" if decision == "approve" else "rejected"
        with self.ledger.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self.get_row(db, draft_id)
            if row["state"] != "pending" or self.clock() >= row["expires_at"]:
                raise ValueError("Only current unexpired drafts can be reviewed")
            if row["fingerprint"] != reviewed_fingerprint:
                raise ValueError("The reviewed fingerprint does not match the draft")
            db.execute("UPDATE outreach_drafts SET state=?,reviewer=?,reviewed_at=? WHERE draft_id=?",
                       (state, reviewer, now, draft_id))
        return state

    def claim(self, draft_id, **outgoing):
        payload = self.payload(**outgoing)
        with self.ledger.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self.get_row(db, draft_id)
            if row["state"] != "approved" or self.clock() >= row["expires_at"]:
                raise ValueError("A current unexpired approval is required")
            supplied = self.manifest(draft_id, row["request_id"], row["crm_record_id"], row["expires_at"], payload)
            if fingerprint(supplied) != row["fingerprint"]:
                raise ValueError("The outgoing draft or destination differs from the approved version")
            db.execute("UPDATE outreach_drafts SET state='claimed',claimed_at=? WHERE draft_id=?",
                       (int(self.clock()), draft_id))
        return supplied

    def finish(self, draft_id, receipt):
        accepted = isinstance(receipt, str) and bool(receipt.strip())
        state = "accepted" if accepted else "unknown"
        with self.ledger.connect() as db:
            updated = db.execute("UPDATE outreach_drafts SET state=?,provider_receipt=? "
                                 "WHERE draft_id=? AND state='claimed'",
                                 (state, receipt if accepted else None, draft_id)).rowcount
            if updated != 1:
                saved = self.get_row(db, draft_id)
                if saved["state"] == "accepted" and (not accepted or saved["provider_receipt"] == receipt):
                    return "accepted"
                raise RuntimeError("Delivery claim could not be finalized")
        return state

    def reconcile_held(self, draft_id, observe):
        """Record positive evidence for a held attempt without invoking the sender."""
        snapshot = self.read_draft(draft_id)
        if snapshot["state"] not in ("claimed", "unknown"):
            raise ValueError("Only a claimed or unknown delivery can be reconciled")
        receipt = observe(snapshot)
        if not isinstance(receipt, str) or not receipt.strip():
            return self.read_draft(draft_id)["state"]
        with self.ledger.connect() as db:
            updated = db.execute(
                "UPDATE outreach_drafts SET state='accepted',provider_receipt=? "
                "WHERE draft_id=? AND state IN ('claimed','unknown') AND fingerprint=?",
                (receipt, draft_id, snapshot["fingerprint"]),
            ).rowcount
            if updated != 1:
                saved = self.get_row(db, draft_id)
                if saved["state"] != "accepted" or saved["provider_receipt"] != receipt:
                    raise ValueError("The held delivery changed during reconciliation")
        return "accepted"


def deliver(approvals, draft_id, sender, **outgoing):
    """Claim an approved draft before calling the supplied transport."""
    descriptor = approvals.claim(draft_id, **outgoing)
    try:
        receipt = sender(descriptor)
    except OSError:
        receipt = None
    return approvals.finish(draft_id, receipt)
