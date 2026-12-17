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


def verify_mailpit_capture(draft, message_id, expected_count):
    listing = json.loads(inbox("messages"))
    assert listing["total"] == expected_count and len(listing["messages"]) == expected_count
    matches = []
    for summary in listing["messages"]:
        capture_id = quote(summary["ID"], safe="")
        captured = BytesParser(policy=policy.default).parsebytes(inbox(f"message/{capture_id}/raw"))
        if captured["Message-ID"] == message_id:
            matches.append(captured)
    assert len(matches) == 1, "Expected exactly one SMTP capture for this draft"
    captured = matches[0]
    assert captured["To"].addresses[0].addr_spec == RECIPIENT and len(captured["To"].addresses) == 1
    assert captured["Subject"] == draft["subject"]
    assert captured.get_content().replace("\r\n", "\n") == draft["body"] + "\n"


def stage_fixture(config, approvals):
    request_id = str(uuid4())
    email = f"approval-{uuid4().hex}@example.invalid"
    code, receipt = demo.api(config["form_port"], "/api/enquiry",
                             {"name": "Synthetic approved enquiry", "email": email,
                              "message": "Synthetic approval rehearsal"},
                             {"Idempotency-Key": request_id})
    records = demo.rows(config, email)
    assert code == 201 and len(records) == 1 and receipt["crm_record_id"] == records[0]["id"]
    payload = {"channel": "email", "recipient_alias": "fixture-recipient",
               "subject": "Synthetic enquiry", "body": "Synthetic follow-up for the recorded request."}
    draft = approvals.stage(request_id, int(time.time()) + 300, **payload)
    assert draft["request_id"] == request_id and draft["crm_record_id"] == records[0]["id"]
    return records[0]["id"], draft, payload


def verify_acknowledgement_loss(config, approvals, ledger):
    record_id, draft, payload = stage_fixture(config, approvals)
    approvals.review(draft["draft_id"], draft["fingerprint"], "local-fixture-reviewer", "approve")
    acknowledgements = []

    def lose_acknowledgement(message):
        assert message["crm_record_id"] == record_id
        acknowledgements.append(send_to_mailpit(message))
        raise TimeoutError("Injected loss after SMTP acceptance")

    assert deliver(approvals, draft["draft_id"], lose_acknowledgement, **payload) == "unknown"
    reopened = ApprovalLedger(Ledger(ledger.path), {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    decision = reopened.read_draft(draft["draft_id"])
    assert decision["state"] == "unknown" and decision["provider_receipt"] is None
    try:
        deliver(reopened, draft["draft_id"], lose_acknowledgement, **payload)
    except ValueError:
        pass
    else:
        raise AssertionError("An unknown approval authorized a second send")

    assert len(acknowledgements) == 1
    verify_mailpit_capture(draft, acknowledgements[0], expected_count=2)
    return {"injection": "after SMTP acceptance and before recording the acknowledgement",
            "crm_record_id": record_id, "durable_outcome": decision["state"],
            "ledger_receipt_recorded": False, "matching_inbox_captures": 1,
            "replay_blocked_after_reopen": True, "smtp_attempts": len(acknowledgements)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mailpit", action="store_true", help="Use a fresh loopback Mailpit inbox")
    args = parser.parse_args()
    output = demo.ROOT / "examples/website-enquiry/approval-verification.json"
    output.unlink(missing_ok=True)
    if args.mailpit:
        assert json.loads(inbox("messages"))["total"] == 0, "Start with an empty disposable inbox"
    config = demo.config()
    ledger = Ledger(demo.STATE / "requests.sqlite")
    approvals = ApprovalLedger(ledger, {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    record_id, draft, payload = stage_fixture(config, approvals)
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
    approvals.review(draft["draft_id"], draft["fingerprint"], "local-fixture-reviewer", "approve")
    blocked({**payload, "body": payload["body"] + " changed"})
    assert not sent
    if args.mailpit:
        assert json.loads(inbox("messages"))["total"] == 0
    assert deliver(approvals, draft["draft_id"], fixture_transport, **payload) == "accepted"
    blocked(payload)
    assert len(sent) == 1 and sent[0]["crm_record_id"] == record_id
    reopened = ApprovalLedger(Ledger(ledger.path), {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    decision = reopened.read_draft(draft["draft_id"])
    assert decision["state"] == "accepted"
    if args.mailpit:
        assert decision["provider_receipt"] == f"<{draft['draft_id']}@example.invalid>"
        verify_mailpit_capture(draft, decision["provider_receipt"], expected_count=1)
    transport = "loopback SMTP to Mailpit" if args.mailpit else "in-process fixture transport"
    result = {"recorded_at": datetime.now(timezone.utc).isoformat(),
              "scope": f"Native n8n and Odoo intake, simulated reviewer, {transport}",
              "crm_record_id": record_id, "crm_receipt_verified_by_independent_read": True,
              "draft_fingerprint": draft["fingerprint"], "draft_linked_to_crm_request": True,
              "unapproved_send_blocked": True, "changed_draft_send_blocked": True,
              "replay_blocked": True, "fixture_send_attempts": len(sent),
              "durable_outcome": decision["state"], "fixture_provider_reference": decision["provider_receipt"],
              "mailpit_capture_count": 1 if args.mailpit else None,
              "mailpit_recipient_subject_and_body_verified": args.mailpit,
              "reviewer_authenticated": False, "live_delivery_verified": False}
    if args.mailpit:
        result["acknowledgement_loss"] = verify_acknowledgement_loss(config, approvals, ledger)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
