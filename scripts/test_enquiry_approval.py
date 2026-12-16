"""Verify the exact-draft approval contract without sending to a provider."""

from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
import json
import sqlite3
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from enquiry_approval import ApprovalLedger, deliver
from enquiry_delivery import Ledger, submit
from enquiry_reviewer import reviewer_endpoint
from enquiry_review_console import review_in_console
from website_crm_demo import api
from enquiry_mailpit_evidence import RECIPIENT, SENDER, observe_mailpit_receipt
from reconcile_rehearsal_delivery import list_held, reconcile_delivery


DRAFT = {"subject": "Synthetic offer", "body": "Synthetic bilingual offer\nعقار تجريبي",
         "channel": "email", "recipient_alias": "test-sales"}
DESTINATIONS = {("email", "test-sales"), ("email", "test-backup"), ("whatsapp", "test-sales")}
LEAD = {"name": "Synthetic", "email": "approval@example.invalid", "message": "Synthetic enquiry"}


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "requests.sqlite"
        self.ledger = Ledger(self.path)
        self.request_id = str(uuid4())
        submit(self.ledger, self.request_id, LEAD, lambda _: (201, {"status": "created", "crm_record_id": 42}))
        self.now = 1000
        self.approvals = self.reopen()
        self.sends = []

    def reopen(self):
        return ApprovalLedger(Ledger(self.path), {"reviewer-1"}, DESTINATIONS, lambda: self.now)

    def draft(self, **changes):
        return self.approvals.stage(self.request_id, self.now + 60, **{**DRAFT, **changes})

    def approve(self, draft):
        self.approvals.review(draft["draft_id"], draft["fingerprint"], "reviewer-1", "approve")

    def sender(self, message):
        self.sends.append(message)
        return "fixture-receipt"

    def test_only_approved_draft_sends_and_cached_draft_survives_reopen(self):
        draft = self.draft()
        with self.assertRaisesRegex(ValueError, "current unexpired approval"):
            deliver(self.approvals, draft["draft_id"], self.sender, **DRAFT)
        self.approve(draft)
        reopened = self.reopen()
        saved = reopened.read_draft(draft["draft_id"])
        self.assertEqual((saved["state"], saved["reviewer"], saved["body"]),
                         ("approved", "reviewer-1", DRAFT["body"]))
        self.assertEqual(deliver(reopened, draft["draft_id"], self.sender, **DRAFT), "accepted")
        self.assertEqual(self.sends[0], {k: v for k, v in draft.items() if k != "fingerprint"})
        with self.assertRaises(ValueError):
            deliver(self.reopen(), draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(len(self.sends), 1)

    def test_rejection_expiry_and_unauthorized_reviewer(self):
        draft = self.draft()
        with self.assertRaisesRegex(ValueError, "not authorized"):
            self.approvals.review(draft["draft_id"], draft["fingerprint"], "visitor", "approve")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            self.approvals.review(draft["draft_id"], "wrong", "reviewer-1", "approve")
        self.approvals.review(draft["draft_id"], draft["fingerprint"], "reviewer-1", "reject")
        with self.assertRaises(ValueError):
            deliver(self.approvals, draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(self.sends, [])

    def test_expiry_at_boundary_blocks_approved_delivery(self):
        draft = self.draft()
        self.approve(draft)
        self.now = draft["expires_at"]
        with self.assertRaisesRegex(ValueError, "current unexpired approval"):
            deliver(self.reopen(), draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(self.sends, [])

    def test_exact_draft_subject_body_channel_and_alias_are_bound(self):
        draft = self.draft()
        self.approve(draft)
        for changed in ({"body": DRAFT["body"] + " "}, {"subject": "Different subject"},
                        {"channel": "whatsapp"}, {"recipient_alias": "test-backup"}):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "differs"):
                deliver(self.approvals, draft["draft_id"], self.sender, **{**DRAFT, **changed})
        with self.assertRaisesRegex(ValueError, "allowlist"):
            self.draft(recipient_alias="customer")
        self.assertEqual(self.sends, [])

    def test_new_version_supersedes_the_previous_approval(self):
        old = self.draft()
        self.approve(old)
        new = self.draft(body="Changed content")
        self.assertEqual(self.reopen().read_draft(old["draft_id"])["state"], "superseded")
        with self.assertRaises(ValueError):
            deliver(self.approvals, old["draft_id"], self.sender, **DRAFT)
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            self.approvals.review(new["draft_id"], old["fingerprint"], "reviewer-1", "approve")
        self.assertEqual(self.sends, [])

    def test_overlapping_delivery_attempts_consume_one_approval(self):
        draft = self.draft()
        self.approve(draft)

        def attempt(_):
            try:
                return deliver(self.reopen(), draft["draft_id"], self.sender, **DRAFT)
            except ValueError:
                return "blocked"

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(attempt, range(8)))
        self.assertEqual(outcomes.count("accepted"), 1)
        self.assertEqual(outcomes.count("blocked"), 7)
        self.assertEqual(len(self.sends), 1)
        with self.assertRaisesRegex(ValueError, "held or completed"):
            self.draft()

    def test_uncertain_transport_holds_the_request(self):
        draft = self.draft()
        self.approve(draft)

        def lose_response(message):
            self.sends.append(message)
            raise TimeoutError("synthetic timeout")

        self.assertEqual(deliver(self.approvals, draft["draft_id"], lose_response, **DRAFT), "unknown")
        self.assertEqual(self.reopen().read_draft(draft["draft_id"])["state"], "unknown")
        with self.assertRaises(ValueError):
            deliver(self.reopen(), draft["draft_id"], self.sender, **DRAFT)
        with self.assertRaisesRegex(ValueError, "held or completed"):
            self.draft()
        self.assertEqual(len(self.sends), 1)

    def test_unconfirmed_legacy_crm_receipt_cannot_stage_a_draft(self):
        key = str(uuid4())
        self.ledger.claim(key, LEAD)
        self.ledger.finish(key, "complete", 201, {"status": "created"})
        with self.assertRaisesRegex(ValueError, "verified record ID"):
            self.approvals.stage(key, self.now + 60, **DRAFT)
        self.assertEqual(self.sends, [])


    def test_loopback_review_requires_authentication_and_binds_server_identity(self):
        draft = self.draft()
        review = {"draft_id": draft["draft_id"], "fingerprint": draft["fingerprint"], "decision": "approve"}
        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            self.assertEqual(api(port, "/review", review)[0], 401)
            self.assertEqual(api(port, "/review", review, {"Authorization": "Bearer incorrect"})[0], 401)
            headers = {"Authorization": credential}
            self.assertEqual(api(port, "/review", {**review, "reviewer": "visitor"}, headers)[0], 400)
            self.assertEqual(api(port, "/review", {**review, "fingerprint": "different"}, headers)[0], 409)
            self.assertEqual(self.approvals.read_draft(draft["draft_id"])["state"], "pending")
            self.assertEqual(api(port, "/review", review, headers), (200, {"state": "approved"}))
            self.assertEqual(api(port, "/review", review, headers)[0], 409)
        self.assertEqual(self.reopen().read_draft(draft["draft_id"])["reviewer"], "reviewer-1")

    def test_loopback_reviewer_endpoint_rejects_unconfigured_identity(self):
        with self.assertRaisesRegex(ValueError, "authorized rehearsal reviewer"):
            with reviewer_endpoint(self.approvals, "visitor"):
                self.fail("Unexpected reviewer listener")


    def test_authenticated_pending_preview_matches_the_exact_draft(self):
        draft = self.draft()
        path = f"/draft/{draft['draft_id']}"
        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            for untrusted in ({}, {"Authorization": "Bearer incorrect"}):
                self.assertEqual(api(port, path, headers=untrusted),
                                 (401, {"error": "reviewer_credential_required"}))
            headers = {"Authorization": credential}
            self.assertEqual(api(port, f"/draft/{uuid4()}", headers=headers), (404, {"error": "draft_not_found"}))
            code, preview = api(port, path, headers=headers)
            self.assertEqual((code, preview), (200, draft))
            self.assertEqual(self.approvals.read_draft(draft["draft_id"])["state"], "pending")
            decision = {"draft_id": preview["draft_id"], "fingerprint": preview["fingerprint"],
                        "decision": "approve"}
            self.assertEqual(api(port, "/review", decision, headers), (200, {"state": "approved"}))
            self.assertEqual(api(port, path, headers=headers), (409, {"error": "draft_not_pending"}))

    def test_preview_hides_superseded_and_expired_drafts(self):
        superseded = self.draft()
        expired = self.draft(body="Replacement draft")
        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            headers = {"Authorization": credential}
            self.assertEqual(api(port, f"/draft/{superseded['draft_id']}", headers=headers),
                             (409, {"error": "draft_not_pending"}))
            self.now = expired["expires_at"]
            self.assertEqual(api(port, f"/draft/{expired['draft_id']}", headers=headers),
                             (409, {"error": "draft_not_pending"}))


    def test_review_console_shows_exact_draft_then_submits_decision(self):
        draft = self.draft(body="عرض تجريبي\nSecond line")
        presented = []

        def approve(_prompt):
            self.assertEqual(json.loads(presented[0]), draft)
            self.assertEqual(self.approvals.read_draft(draft["draft_id"])["state"], "pending")
            return "approve"

        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            result = review_in_console(port, credential, draft["draft_id"], ask=approve, show=presented.append)
        self.assertEqual(result, "approved")
        self.assertNotIn(credential, presented[0])

    def test_review_console_cancel_and_reject_do_not_authorize_delivery(self):
        draft = self.draft()
        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            for choice in ("", "   "):
                self.assertIsNone(review_in_console(port, credential, draft["draft_id"],
                                                   ask=lambda _: choice, show=lambda _: None))
                self.assertEqual(self.approvals.read_draft(draft["draft_id"])["state"], "pending")
            self.assertEqual(review_in_console(port, credential, draft["draft_id"],
                                               ask=lambda _: "reject", show=lambda _: None), "rejected")
        with self.assertRaises(ValueError):
            deliver(self.approvals, draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(self.sends, [])

    def test_review_console_escapes_controls_and_blocks_a_changed_version(self):
        draft = self.draft(body="Arabic نص and \x1b[31m and \u202e")
        presented = []

        def replace_then_approve(_prompt):
            self.draft(body="New version")
            return "approve"

        with reviewer_endpoint(self.approvals, "reviewer-1") as (port, credential):
            with self.assertRaisesRegex(ValueError, "HTTP 409"):
                review_in_console(port, credential, draft["draft_id"],
                                  ask=replace_then_approve, show=presented.append)
        self.assertEqual(json.loads(presented[0]), draft)
        self.assertIn("نص", presented[0])
        self.assertNotIn("\x1b", presented[0])
        self.assertNotIn("\u202e", presented[0])
        self.assertEqual(self.approvals.read_draft(draft["draft_id"])["state"], "superseded")


    def test_reconcile_held_records_positive_proof_without_a_second_send(self):
        draft = self.draft()
        self.approve(draft)
        with self.assertRaisesRegex(ValueError, "Only a claimed or unknown"):
            self.approvals.reconcile_held(draft["draft_id"], lambda _: self.fail("Unexpected observer"))

        def lose_receipt(message):
            self.sends.append(message)
            return None

        self.assertEqual(deliver(self.approvals, draft["draft_id"], lose_receipt, **DRAFT), "unknown")
        self.assertEqual(self.approvals.reconcile_held(draft["draft_id"], lambda _: None), "unknown")
        self.assertIsNone(self.reopen().read_draft(draft["draft_id"])["provider_receipt"])
        observed = []

        def observe(snapshot):
            observed.append(snapshot["fingerprint"])
            return "<fixture-proof@example.invalid>"

        self.assertEqual(self.approvals.reconcile_held(draft["draft_id"], observe), "accepted")
        self.assertEqual(observed, [draft["fingerprint"]])
        saved = self.reopen().read_draft(draft["draft_id"])
        self.assertEqual((saved["state"], saved["provider_receipt"]), ("accepted", "<fixture-proof@example.invalid>"))
        with self.assertRaises(ValueError):
            deliver(self.reopen(), draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(len(self.sends), 1)

    def test_mailpit_observer_requires_one_complete_matching_capture(self):
        draft = {"draft_id": str(uuid4()), **DRAFT, "recipient_alias": "fixture-recipient"}
        expected = f"<{draft['draft_id']}@example.invalid>"

        def message(**changes):
            values = {"Message-ID": expected, "From": SENDER, "To": RECIPIENT,
                      "Subject": draft["subject"], "body": draft["body"], **changes}
            item = EmailMessage()
            item.set_content(values.pop("body"))
            for header, value in values.items():
                item[header] = value
            return item.as_bytes()

        def reader(entries, total=None):
            def read(path):
                if path == "messages":
                    return json.dumps({"total": len(entries) if total is None else total,
                                       "messages": [{"ID": key} for key in entries]}).encode()
                return entries[path.split("/")[1]]
            return read

        other = message(**{"Message-ID": "<other@example.invalid>"})
        self.assertEqual(observe_mailpit_receipt(draft, reader({"wrong": other, "right": message()})), expected)
        self.assertIsNone(observe_mailpit_receipt(draft, reader({})))
        self.assertIsNone(observe_mailpit_receipt(draft, reader({"right": message()}, total=2)))
        self.assertIsNone(observe_mailpit_receipt(draft, reader({"one": message(), "two": message()})))
        for changes in ({"body": "Wrong text"}, {"Subject": "Wrong title"},
                        {"To": "wrong@example.invalid"}, {"From": "wrong@example.invalid"}):
            with self.subTest(changes=changes):
                self.assertIsNone(observe_mailpit_receipt(draft, reader({"right": message(**changes)})))


    def test_claimed_delivery_recovers_only_from_positive_evidence_without_resend(self):
        draft = self.draft()
        self.approve(draft)
        self.approvals.claim(draft["draft_id"], **DRAFT)
        reopened = self.reopen()
        self.assertEqual(reopened.reconcile_held(draft["draft_id"], lambda _: None), "claimed")
        with self.assertRaises(ValueError):
            deliver(reopened, draft["draft_id"], self.sender, **DRAFT)
        self.assertEqual(reopened.reconcile_held(draft["draft_id"], lambda _: "observed-receipt"), "accepted")
        saved = self.reopen().read_draft(draft["draft_id"])
        self.assertEqual((saved["state"], saved["provider_receipt"]), ("accepted", "observed-receipt"))
        self.assertEqual(self.sends, [])

    def test_late_sender_completion_preserves_reconciled_receipt(self):
        draft = self.draft()
        self.approve(draft)

        def sender(message):
            self.sends.append(message)
            self.assertEqual(self.reopen().reconcile_held(draft["draft_id"], lambda _: "observed-receipt"), "accepted")
            raise TimeoutError("Receipt arrived through independent evidence")

        self.assertEqual(deliver(self.approvals, draft["draft_id"], sender, **DRAFT), "accepted")
        self.assertEqual(self.reopen().finish(draft["draft_id"], "observed-receipt"), "accepted")
        with self.assertRaisesRegex(RuntimeError, "could not be finalized"):
            self.reopen().finish(draft["draft_id"], "different-receipt")
        self.assertEqual(self.reopen().read_draft(draft["draft_id"])["provider_receipt"], "observed-receipt")
        self.assertEqual(len(self.sends), 1)


    def test_operator_list_and_inspect_hide_draft_text_and_leave_claim_held(self):
        draft = self.draft()
        self.approve(draft)
        self.approvals.claim(draft["draft_id"], **DRAFT)
        self.assertEqual(list_held(self.path), [
            {"draft_id": draft["draft_id"], "crm_record_id": 42, "state": "claimed"}
        ])
        preview = reconcile_delivery(self.path, draft["draft_id"], observe=lambda _: "<observed>")
        self.assertEqual(preview["evidence"], "exact_capture")
        self.assertEqual(preview["state_after"], "claimed")
        self.assertNotIn(DRAFT["body"], json.dumps(preview))
        self.assertIsNone(self.reopen().read_draft(draft["draft_id"])["provider_receipt"])

    def test_operator_apply_requires_evidence_and_does_not_reapply_acceptance(self):
        draft = self.draft()
        self.approve(draft)
        self.assertEqual(deliver(self.approvals, draft["draft_id"], lambda _: None, **DRAFT), "unknown")
        withheld = reconcile_delivery(self.path, draft["draft_id"], apply=True, observe=lambda _: None)
        self.assertEqual((withheld["evidence"], withheld["state_after"]), ("no_exact_capture", "unknown"))
        confirmed = reconcile_delivery(self.path, draft["draft_id"], apply=True, observe=lambda _: "<observed>")
        self.assertEqual(confirmed["state_after"], "accepted")
        self.assertEqual(self.reopen().read_draft(draft["draft_id"])["provider_receipt"], "<observed>")
        self.assertEqual(list_held(self.path), [])
        replay = reconcile_delivery(self.path, draft["draft_id"], apply=True,
                                    observe=lambda _: self.fail("Unexpected mailbox lookup"))
        self.assertEqual(replay["evidence"], "not_held")

    def test_operator_inspection_does_not_create_a_missing_ledger(self):
        missing = self.path.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            list_held(missing)
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
