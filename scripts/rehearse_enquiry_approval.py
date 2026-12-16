"""Rehearse an exact-draft approval using a native Odoo receipt and disposable transport."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate
import json
import smtplib
import time
from urllib.parse import quote
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

from enquiry_approval import ApprovalLedger, deliver
from enquiry_delivery import Ledger
from enquiry_reviewer import reviewer_endpoint
from enquiry_review_console import review_in_console
import website_crm_demo as demo


MAILPIT_SMTP_PORT = 18125
MAILPIT_API = "http://127.0.0.1:18825/api/v1"
SENDER = "enquiry-rehearsal@example.invalid"
RECIPIENT = "approved-rehearsal@example.invalid"


def inbox(path):
    with build_opener(ProxyHandler({})).open(f"{MAILPIT_API}/{path}", timeout=5) as response:
        return response.read()


def send_to_mailpit(draft):
    if (draft["channel"], draft["recipient_alias"]) != ("email", "fixture-recipient"):
        raise ValueError("Mailpit rehearsals use one fixed test recipient")
    message_id = f"<{draft['draft_id']}@example.invalid>"
    message = EmailMessage(policy=policy.SMTP)
    message["Message-ID"] = message_id
    message["Date"] = formatdate(usegmt=True)
    message["From"] = SENDER
    message["To"] = RECIPIENT
    message["Subject"] = draft["subject"]
    message.set_content(draft["body"])
    with closing(smtplib.SMTP("127.0.0.1", MAILPIT_SMTP_PORT, timeout=5)) as smtp:
        smtp.send_message(message, from_addr=SENDER, to_addrs=[RECIPIENT])
    return message_id


def verify_mailpit_capture(draft, message_id):
    listing = json.loads(inbox("messages"))
    assert listing["total"] == 1 and len(listing["messages"]) == 1
    capture_id = quote(listing["messages"][0]["ID"], safe="")
    captured = BytesParser(policy=policy.default).parsebytes(inbox(f"message/{capture_id}/raw"))
    assert captured["Message-ID"] == message_id
    assert captured["To"].addresses[0].addr_spec == RECIPIENT and len(captured["To"].addresses) == 1
    assert captured["Subject"] == draft["subject"]
    assert captured.get_content().replace("\r\n", "\n") == draft["body"] + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mailpit", action="store_true", help="Use a fresh loopback Mailpit inbox")
    parser.add_argument("--interactive", action="store_true", help="Show the synthetic draft and ask for a decision")
    args = parser.parse_args()
    output = demo.ROOT / "examples/website-enquiry/approval-verification.json"
    output.unlink(missing_ok=True)
    if args.mailpit:
        assert json.loads(inbox("messages"))["total"] == 0, "Start with an empty disposable inbox"
    config = demo.config()
    request_id = str(uuid4())
    email = f"approval-{uuid4().hex}@example.invalid"
    code, receipt = demo.api(config["form_port"], "/api/enquiry",
                             {"name": "Synthetic approved enquiry", "email": email,
                              "message": "Synthetic approval rehearsal"},
                             {"Idempotency-Key": request_id})
    records = demo.rows(config, email)
    assert code == 201 and len(records) == 1 and receipt["crm_record_id"] == records[0]["id"]
    ledger = Ledger(demo.STATE / "requests.sqlite")
    reviewer = "local-fixture-reviewer"
    approvals = ApprovalLedger(ledger, {reviewer}, {("email", "fixture-recipient")})
    payload = {"channel": "email", "recipient_alias": "fixture-recipient",
               "subject": "Synthetic enquiry", "body": "Synthetic follow-up for the recorded request."}
    draft = approvals.stage(request_id, int(time.time()) + 300, **payload)
    assert draft["request_id"] == request_id and draft["crm_record_id"] == records[0]["id"]
    sent = []

    def fixture_transport(message):
        sent.append(message)
        return send_to_mailpit(message) if args.mailpit else "fixture-accepted-01"

    def blocked(candidate):
        try:
            deliver(approvals, draft["draft_id"], fixture_transport, **candidate)
        except ValueError:
            return
        raise AssertionError("Unexpected authorization")

    blocked(payload)
    with reviewer_endpoint(approvals, reviewer) as (port, credential):
        path = f"/draft/{draft['draft_id']}"
        headers = {"Authorization": credential}
        for untrusted in ({}, {"Authorization": "Bearer incorrect"}):
            assert demo.api(port, path, headers=untrusted) == (401, {"error": "reviewer_credential_required"})
        assert demo.api(port, f"/draft/{uuid4()}", headers=headers) == (404, {"error": "draft_not_found"})
        code, preview = demo.api(port, path, headers=headers)
        assert code == 200 and preview == draft
        assert approvals.read_draft(draft["draft_id"])["state"] == "pending"
        review = {"draft_id": preview["draft_id"], "fingerprint": preview["fingerprint"], "decision": "approve"}
        assert demo.api(port, "/review", review)[0] == 401
        assert demo.api(port, "/review", review, {"Authorization": "Bearer incorrect"})[0] == 401
        assert demo.api(port, "/review", {**review, "reviewer": "spoofed-reviewer"}, headers)[0] == 400
        assert demo.api(port, "/review", {**review, "fingerprint": "different"}, headers)[0] == 409
        assert approvals.read_draft(draft["draft_id"])["state"] == "pending"
        assert review_in_console(port, credential, draft["draft_id"], ask=lambda _: "", show=lambda _: None) is None
        assert approvals.read_draft(draft["draft_id"])["state"] == "pending"
        if args.interactive:
            state = review_in_console(port, credential, draft["draft_id"])
            if state in (None, "rejected"):
                assert approvals.read_draft(draft["draft_id"])["state"] == ("pending" if state is None else "rejected")
                assert not sent
                print("Review cancelled or rejected. No email was sent.")
                return
        else:
            presented = []
            state = review_in_console(port, credential, draft["draft_id"], ask=lambda _: "approve", show=presented.append)
            assert len(presented) == 1 and json.loads(presented[0]) == draft
        assert state == "approved"
        assert demo.api(port, "/review", review, headers)[0] == 409
        assert demo.api(port, path, headers=headers) == (409, {"error": "draft_not_pending"})
    blocked({**payload, "body": payload["body"] + " changed"})
    assert not sent
    if args.mailpit:
        assert json.loads(inbox("messages"))["total"] == 0
    assert deliver(approvals, draft["draft_id"], fixture_transport, **payload) == "accepted"
    blocked(payload)
    assert len(sent) == 1 and sent[0]["crm_record_id"] == records[0]["id"]
    reopened = ApprovalLedger(Ledger(ledger.path), {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    decision = reopened.read_draft(draft["draft_id"])
    assert decision["state"] == "accepted" and decision["reviewer"] == reviewer
    if args.mailpit:
        assert decision["provider_receipt"] == f"<{draft['draft_id']}@example.invalid>"
        verify_mailpit_capture(draft, decision["provider_receipt"])
    transport = "loopback SMTP to Mailpit" if args.mailpit else "in-process fixture transport"
    result = {"recorded_at": datetime.now(timezone.utc).isoformat(),
              "scope": f"Native n8n and Odoo intake, authenticated loopback reviewer fixture, {transport}",
              "crm_record_id": records[0]["id"], "crm_receipt_verified_by_independent_read": True,
              "draft_fingerprint": draft["fingerprint"], "draft_linked_to_crm_request": True,
              "unapproved_send_blocked": True, "changed_draft_send_blocked": True,
              "replay_blocked": True, "fixture_send_attempts": len(sent),
              "durable_outcome": decision["state"], "fixture_provider_reference": decision["provider_receipt"],
              "mailpit_capture_count": 1 if args.mailpit else None,
              "mailpit_recipient_subject_and_body_verified": args.mailpit,
              "reviewer_authenticated": True, "reviewer_bound_by_server": True,
              "unauthenticated_preview_blocked": True, "wrong_preview_credential_blocked": True,
              "unknown_preview_not_found": True, "exact_pending_draft_preview_verified": True,
              "preview_preserved_pending_state": True, "approval_bound_to_preview": True, "console_review_verified": True,
              "cancelled_console_review_left_draft_pending": True,
              "decided_draft_preview_blocked": True,
              "unauthenticated_review_blocked": True, "wrong_credential_blocked": True,
              "client_reviewer_override_blocked": True, "changed_fingerprint_review_blocked": True,
              "review_replay_blocked": True, "live_delivery_verified": False}
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
