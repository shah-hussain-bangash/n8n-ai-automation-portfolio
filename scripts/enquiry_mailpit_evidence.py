"""Read-only checks against the disposable Mailpit inbox."""

from email import policy
from email.parser import BytesParser
import json
from urllib.parse import quote
from urllib.request import ProxyHandler, build_opener


MAILPIT_API = "http://127.0.0.1:18825/api/v1"
SENDER = "enquiry-rehearsal@example.invalid"
RECIPIENT = "approved-rehearsal@example.invalid"


def inbox(path):
    with build_opener(ProxyHandler({})).open(f"{MAILPIT_API}/{path}", timeout=5) as response:
        return response.read()



def observe_mailpit_receipt(draft, read_inbox=inbox):
    if (draft["channel"], draft["recipient_alias"]) != ("email", "fixture-recipient"):
        return None
    expected_id = f"<{draft['draft_id']}@example.invalid>"
    listing = json.loads(read_inbox("messages"))
    entries = listing["messages"]
    if listing["total"] != len(entries):
        return None

    matches = []
    for entry in entries:
        capture_id = quote(entry["ID"], safe="")
        captured = BytesParser(policy=policy.default).parsebytes(read_inbox(f"message/{capture_id}/raw"))
        if expected_id in captured.get_all("Message-ID", []):
            matches.append(captured)
    if len(matches) != 1:
        return None

    captured = matches[0]
    body = draft["body"].replace("\r\n", "\n").replace("\r", "\n")
    if not body.endswith("\n"):
        body += "\n"
    if captured.get_all("Message-ID") != [expected_id] or captured.get_all("Subject") != [draft["subject"]] \
            or captured.get_content_type() != "text/plain" or captured.is_multipart():
        return None
    for header, address in (("From", SENDER), ("To", RECIPIENT)):
        headers = captured.get_all(header, [])
        if len(headers) != 1 or [item.addr_spec for item in headers[0].addresses] != [address]:
            return None
    if captured.get_content().replace("\r\n", "\n") != body:
        return None
    return expected_id

