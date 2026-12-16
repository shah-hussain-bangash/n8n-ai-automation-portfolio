"""Inspect or reconcile a held delivery in the local Mailpit rehearsal."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from uuid import UUID

from enquiry_approval import ApprovalLedger
from enquiry_delivery import Ledger
from enquiry_mailpit_evidence import observe_mailpit_receipt
from website_crm_demo import STATE


HELD = ("claimed", "unknown")


def open_readonly(path):
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def list_held(path):
    with closing(open_readonly(path)) as db:
        return [dict(row) for row in db.execute(
            "SELECT draft_id,crm_record_id,state FROM outreach_drafts "
            "WHERE state IN (?,?) ORDER BY claimed_at,draft_id", HELD,
        )]


def reconcile_delivery(path, draft_id, *, apply=False, observe=observe_mailpit_receipt):
    with closing(open_readonly(path)) as db:
        snapshot = ApprovalLedger.snapshot(ApprovalLedger.get_row(db, draft_id))
    state = snapshot["state"]
    result = {"draft_id": draft_id, "crm_record_id": snapshot["crm_record_id"],
              "state_before": state, "state_after": state, "evidence": "not_held"}
    if state not in HELD:
        return result

    receipt = observe(snapshot)
    if not isinstance(receipt, str) or not receipt.strip():
        result["evidence"] = "no_exact_capture"
        return result

    result["evidence"] = "exact_capture"
    result["observed_message_id"] = receipt
    if apply:
        approvals = ApprovalLedger(Ledger(path), (), ())
        def confirm(current):
            return receipt if current["fingerprint"] == snapshot["fingerprint"] else None

        result["state_after"] = approvals.reconcile_held(draft_id, confirm)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="List held drafts without reading message text")
    for name in ("inspect", "apply"):
        sub.add_parser(name).add_argument("draft_id", type=UUID)
    args = parser.parse_args()
    ledger = STATE / "requests.sqlite"
    try:
        result = (list_held(ledger) if args.action == "list" else
                  reconcile_delivery(ledger, str(args.draft_id), apply=args.action == "apply"))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Reconciliation unavailable: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
