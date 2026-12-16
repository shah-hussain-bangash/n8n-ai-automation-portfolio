"""Rehearse an exact-draft approval using a native Odoo receipt and a fake transport."""

from datetime import datetime, timezone
import json
import time
from uuid import uuid4

from enquiry_approval import ApprovalLedger, deliver
from enquiry_delivery import Ledger
import website_crm_demo as demo


def main():
    output = demo.ROOT / "examples/website-enquiry/approval-verification.json"
    output.unlink(missing_ok=True)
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
    approvals = ApprovalLedger(ledger, {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    payload = {"channel": "email", "recipient_alias": "fixture-recipient",
               "subject": "Synthetic enquiry", "body": "Synthetic follow-up for the recorded request."}
    draft = approvals.stage(request_id, int(time.time()) + 300, **payload)
    assert draft["request_id"] == request_id and draft["crm_record_id"] == records[0]["id"]
    sent = []

    def fake_transport(message):
        sent.append(message)
        return "fixture-accepted-01"

    def blocked(candidate):
        try:
            deliver(approvals, draft["draft_id"], fake_transport, **candidate)
        except ValueError:
            return
        raise AssertionError("Unexpected authorization")

    blocked(payload)
    approvals.review(draft["draft_id"], draft["fingerprint"], "local-fixture-reviewer", "approve")
    blocked({**payload, "body": payload["body"] + " changed"})
    assert not sent
    assert deliver(approvals, draft["draft_id"], fake_transport, **payload) == "accepted"
    blocked(payload)
    assert len(sent) == 1 and sent[0]["crm_record_id"] == records[0]["id"]
    reopened = ApprovalLedger(Ledger(ledger.path), {"local-fixture-reviewer"}, {("email", "fixture-recipient")})
    decision = reopened.read_draft(draft["draft_id"])
    result = {"recorded_at": datetime.now(timezone.utc).isoformat(),
              "scope": "Native n8n and Odoo intake; local simulated reviewer and fake outbound transport",
              "crm_record_id": records[0]["id"], "crm_receipt_verified_by_independent_read": True,
              "draft_fingerprint": draft["fingerprint"], "draft_linked_to_crm_request": True,
              "unapproved_send_blocked": True, "changed_draft_send_blocked": True,
              "replay_blocked": True, "fixture_send_attempts": len(sent),
              "durable_outcome": decision["state"], "fixture_provider_reference": decision["provider_receipt"],
              "live_delivery_verified": False}
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
