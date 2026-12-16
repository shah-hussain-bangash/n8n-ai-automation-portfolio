"""Authenticate a reviewer over loopback for the disposable approval rehearsal."""

from contextlib import contextmanager
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from secrets import token_urlsafe
from threading import Thread
from uuid import UUID


@contextmanager
def reviewer_endpoint(approvals, reviewer):
    if reviewer not in approvals.reviewers:
        raise ValueError("Configure an authorized rehearsal reviewer")

    credential = "Bearer " + token_urlsafe(32)
    expected = credential.encode("ascii")

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, *_args):
            pass

        def reply(self, status, body):
            data = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            if status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def authorized(self):
            authorization = self.headers.get_all("Authorization", [])
            if len(authorization) == 1 and compare_digest(authorization[0].encode("utf-8"), expected):
                return True
            self.reply(401, {"error": "reviewer_credential_required"})
            return False

        def do_GET(self):
            prefix = "/draft/"
            if not self.path.startswith(prefix):
                return self.reply(404, {"error": "not_found"})
            if not self.authorized():
                return
            try:
                draft_id = str(UUID(self.path[len(prefix):]))
                snapshot = approvals.read_draft(draft_id)
            except ValueError:
                return self.reply(404, {"error": "draft_not_found"})

            if snapshot["state"] != "pending" or approvals.clock() >= snapshot["expires_at"]:
                return self.reply(409, {"error": "draft_not_pending"})
            fields = ("draft_id", "request_id", "crm_record_id", "subject", "body",
                      "channel", "recipient_alias", "expires_at", "fingerprint")
            return self.reply(200, {field: snapshot[field] for field in fields})

        def do_POST(self):
            if self.path != "/review":
                return self.reply(404, {"error": "not_found"})
            if not self.authorized():
                return

            lengths = self.headers.get_all("Content-Length", [])
            try:
                if len(lengths) != 1 or self.headers.get("Transfer-Encoding"):
                    raise ValueError("An explicit body length is required")
                length = int(lengths[0])
                if not 0 < length <= 2048 or self.headers.get_content_type() != "application/json":
                    raise ValueError("Expected a small JSON request")
                body = json.loads(self.rfile.read(length))
                required = {"draft_id", "fingerprint", "decision"}
                if not isinstance(body, dict) or body.keys() != required or any(
                    not isinstance(value, str) or not value for value in body.values()
                ) or body["decision"] not in {"approve", "reject"}:
                    raise ValueError("Invalid review request")
            except (ValueError, TimeoutError):
                return self.reply(400, {"error": "invalid_review_request"})

            try:
                state = approvals.review(body["draft_id"], body["fingerprint"], reviewer, body["decision"])
            except ValueError:
                return self.reply(409, {"error": "review_conflict"})
            return self.reply(200, {"state": state})

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        thread.start()
        try:
            yield server.server_port, credential
        finally:
            server.shutdown()
            thread.join()
