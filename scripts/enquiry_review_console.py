"""Present and review an exact pending draft in the local rehearsal console."""

import json
import unicodedata

from website_crm_demo import api


def printable_snapshot(preview):
    # Keep Arabic text readable while displaying terminal and bidi controls literally.
    snapshot = json.dumps(preview, ensure_ascii=False, indent=2)
    return "".join(
        json.dumps(character)[1:-1]
        if character != "\n" and unicodedata.category(character) in {"Cc", "Cf", "Zl", "Zp"}
        else character
        for character in snapshot
    )


def review_in_console(port, credential, draft_id, *, ask=input, show=print):
    headers = {"Authorization": credential}
    status, preview = api(port, f"/draft/{draft_id}", headers=headers)
    if status != 200:
        raise ValueError(f"Pending draft unavailable (HTTP {status})")

    show(printable_snapshot(preview))
    try:
        decision = ask("Type approve or reject, or press Enter to cancel: ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if not decision:
        return None
    if decision not in {"approve", "reject"}:
        raise ValueError("Review cancelled: use approve or reject")

    request = {"draft_id": preview["draft_id"], "fingerprint": preview["fingerprint"], "decision": decision}
    status, result = api(port, "/review", request, headers)
    if status != 200:
        raise ValueError(f"Review was not recorded (HTTP {status})")
    return result["state"]
