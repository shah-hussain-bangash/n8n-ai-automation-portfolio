"""Rehearse approved LinkedIn image reuse across an isolated n8n restart."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import socket
import sqlite3
import subprocess
import tempfile
from threading import Thread
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

from rehearse_uptime import run_n8n


WORKFLOW_ID = "linkedin-media-restart"
RECEIPTS = {
    "approve": "urn:li:share:6844785523593134080",
    "approve-ugc": "urn:li:ugcPost:68447855235931240",
    "wrong-receipt": "urn:li:person:123",
    "writeback-error": "urn:li:share:6844785523593134080",
    "overlap-a": "urn:li:share:901",
    "overlap-b": "urn:li:share:901",
}
IMAGE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aKJ0AAAAASUVORK5CYII="
)


@contextmanager
def loopback_provider(events, rows):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/image":
                self.send_error(404)
                return
            events.put(("/image", None, None))
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(IMAGE)))
            self.end_headers()
            self.wfile.write(IMAGE)

        def do_POST(self):
            if self.path not in {"/review", "/publish", "/reject", "/writeback", "/reconcile", "/claim"}:
                self.send_error(404)
                return
            payload = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            events.put((self.path, self.headers.get("X-Resume-URL"), payload))
            scenario = self.headers.get("X-Rehearsal-Case")
            receipt = RECEIPTS.get(scenario) if self.path == "/publish" else None
            result = {"urn": receipt} if receipt else {"received": True}
            status = 201 if self.path == "/publish" else 200
            if self.path == "/publish" and scenario == "publisher-error":
                status, result = 503, {"error": "Synthetic publisher failure"}
            if self.path in {"/claim", "/writeback", "/reconcile"}:
                fields = json.loads(payload)
                expected_failures = {("/claim", "fixture-claim-error"), ("/writeback", "fixture-writeback-error")}
                if (self.path, fields["ID"]) in expected_failures:
                    status, result = 503, {"error": "Synthetic Sheets write failure"}
                else:
                    rows[fields["ID"]] = fields["Status"]
                    result = fields
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def make_fixture(source, provider, queue):
    exported = json.loads(source)
    original = {node["name"]: node for node in exported["nodes"]}
    if exported["active"] or original["If"].get("disabled"):
        raise RuntimeError("Expected the inactive export and enabled approval gate.")

    def node(name, kind, version, parameters):
        return {
            "id": name, "name": name, "type": f"n8n-nodes-base.{kind}",
            "typeVersion": version, "position": [0, 0], "parameters": parameters,
        }

    def post(name, path, binary=False, headers=(), fields=None):
        parameters = {"method": "POST", "url": provider + path, "options": {"timeout": 5000}}
        if binary:
            parameters.update(sendBody=True, contentType="binaryData", inputDataFieldName="data")
        if headers:
            parameters.update(sendHeaders=True, headerParameters={"parameters": [
                {"name": key, "value": value} for key, value in headers
            ]})
        if fields:
            parameters.update(sendBody=True, bodyParameters={"parameters": [
                {"name": key, "value": value} for key, value in fields.items()
            ]})
        return node(name, "httpRequest", 4.2, parameters)

    entry = node("Entry", "webhook", 2, {"httpMethod": "GET", "path": WORKFLOW_ID, "responseMode": "onReceived"})
    entry["webhookId"] = WORKFLOW_ID
    waiting = node("Wait for fixture decision", "wait", 1.1, {
        "resume": "webhook", "httpMethod": "POST", "responseMode": "onReceived", "options": {},
    })
    waiting["webhookId"] = WORKFLOW_ID + "-resume"
    publisher = post("Create a post1", "/publish", binary=True, headers=(
        ("X-Rehearsal-Case", "={{ $('Entry').first().json.query.scenario }}"),
    ))
    publisher["onError"] = original["Create a post1"]["onError"]
    claim = original["Acquire LinkedIn publication claim"]
    claim["parameters"]["options"]["queryReplacement"] = (
        claim["parameters"]["options"]["queryReplacement"].replace("REPLACE_WITH_LINKEDIN_QUEUE_KEY", queue)
    )
    claim["credentials"] = {"postgres": {"id": "linkedinFixturePg", "name": "LinkedIn fixture database"}}
    nodes = [
        entry,
        node("Download file", "httpRequest", 4.2, {
            "url": provider + "/image",
            "options": {"response": {"response": {"responseFormat": "file", "outputPropertyName": "data"}}},
        }),
        post("Review sink", "/review", binary=True, headers=(("X-Resume-URL", "={{ $execution.resumeUrl }}"),)),
        waiting,
        node("Decode fixture decision", "code", 2, {
            "jsCode": "return [{json: {data: {approved: $input.first().json.body.approved === true}}}];",
        }),
        node("Prepare LinkedIn Post", "code", 2, {
            "jsCode": "const scenario = $('Entry').first().json.query.scenario; "
                      "const id = scenario.startsWith('overlap-') ? 'overlap' : scenario; "
                      "return [{json: {ID: 'fixture-' + id, data: $input.first().json.data}}];",
        }),
        original["If"], original["Use Reviewed Image"], original["Verify Reviewed Image Bytes"], claim,
        original["LinkedIn publication claim acquired?"], original["LinkedIn publication claim unavailable"],
        post("Mark row Publishing", "/claim", fields=original["Mark row Publishing"]["parameters"]["columns"]["value"]),
        original["Restore reviewed image for LinkedIn"], publisher,
        original["LinkedIn post receipt valid?"], original["LinkedIn receipt missing"],
        post("Writeback sink", "/writeback", fields={
            key: original["Update row in sheet1"]["parameters"]["columns"]["value"][key]
            for key in ("ID", "Status", "LinkedIn URL")
        }),
        post("Reconciliation sink", "/reconcile",
             fields=original["Hold row for LinkedIn reconciliation"]["parameters"]["columns"]["value"]),
        post("Reject sink", "/reject"),
    ]
    graph = {
        "Entry": [["Download file"]], "Download file": [["Review sink"]],
        "Review sink": [["Wait for fixture decision"]],
        "Wait for fixture decision": [["Decode fixture decision"]],
        "Decode fixture decision": [["Prepare LinkedIn Post"]],
        "Prepare LinkedIn Post": [["If"]],
        "If": [["Use Reviewed Image"], ["Reject sink"]],
        "Use Reviewed Image": [["Verify Reviewed Image Bytes"]],
        "Verify Reviewed Image Bytes": [["Acquire LinkedIn publication claim"]],
        "Acquire LinkedIn publication claim": [["LinkedIn publication claim acquired?"]],
        "LinkedIn publication claim acquired?": [["Mark row Publishing"], ["LinkedIn publication claim unavailable"]],
        "Mark row Publishing": [["Restore reviewed image for LinkedIn"]],
        "Restore reviewed image for LinkedIn": [["Create a post1"]],
        "Create a post1": [["LinkedIn post receipt valid?"], ["Reconciliation sink"]],
        "LinkedIn post receipt valid?": [["Writeback sink"], ["Reconciliation sink"]],
        "Reconciliation sink": [["LinkedIn receipt missing"]],
    }
    connections = {
        name: {"main": [[{"node": item, "type": "main", "index": 0} for item in output]
                        for output in outputs]}
        for name, outputs in graph.items()
    }
    return {"id": WORKFLOW_ID, "name": WORKFLOW_ID, "active": False, "nodes": nodes,
            "connections": connections, "settings": {"executionOrder": "v1"}}


def poll(check, description, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            result = check()
            if result:
                return result
        except (URLError, TimeoutError, sqlite3.OperationalError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {description}.")


def get(url):
    with urlopen(url, timeout=5) as response:
        return response.status


def trigger(address, scenario):
    try:
        return get(address + "/webhook/" + WORKFLOW_ID + "?scenario=" + scenario) == 200
    except HTTPError as error:
        if error.code == 404:
            return False
        raise RuntimeError(f"Fixture webhook returned {error.code}: {error.read().decode()}") from error


def get_event(events):
    try:
        return events.get(timeout=20)
    except Empty as error:
        raise RuntimeError("No expected loopback event was received.") from error


@contextmanager
def running(exe, env, address, directory, phase):
    log_path = directory / f"{phase}.log"
    with log_path.open("w") as log:
        proc = subprocess.Popen([exe, "start"], env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            poll(lambda: proc.poll() is None and get(address + "/healthz/readiness") == 200,
                 f"n8n readiness during {phase}", timeout=50)
            yield proc.pid
        except Exception as error:
            raise RuntimeError(f"{phase}: {error}\n{log_path.read_text()[-5000:]}") from error
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)


def execution_status(database, execution_id, expected):
    with sqlite3.connect(database) as connection:
        row = connection.execute("SELECT status FROM execution_entity WHERE id = ?", (execution_id,)).fetchone()
    return bool(row and row[0] == expected)


def stored_images(directory):
    return {
        path for path in directory.rglob("*")
        if path.is_file() and path.stat().st_size == len(IMAGE) and path.read_bytes() == IMAGE
    }


def execution_error(database, execution_id):
    with sqlite3.connect(database) as connection:
        row = connection.execute("SELECT data FROM execution_data WHERE executionId = ?", (execution_id,)).fetchone()
    return row[0] if row else ""


def postgres(sql, *, queue=None):
    env = {**os.environ, "PGHOST": "127.0.0.1", "PGPORT": os.environ.get("LINKEDIN_TEST_PG_PORT", "5432"),
           "PGUSER": "linkedin_fixture", "PGDATABASE": "linkedin_fixture",
           "PGPASSWORD": os.environ["LINKEDIN_TEST_PG_PASSWORD"], "PGSSLMODE": "disable",
           "PGCONNECT_TIMEOUT": "5"}
    command = ["psql", "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1"]
    if queue:
        command.extend(["-v", f"queue={queue}"])
    result = subprocess.run(command, env=env, input=sql, text=True, capture_output=True, check=True, timeout=15)
    return result.stdout.strip()


def run(exe, source, directory, provider, events, rows, schema):
    with socket.socket() as server, socket.socket() as broker:
        server.bind(("127.0.0.1", 0))
        broker.bind(("127.0.0.1", 0))
        port, broker_port = server.getsockname()[1], broker.getsockname()[1]
    address = f"http://127.0.0.1:{port}"
    settings = {
        "N8N_USER_FOLDER": str(directory), "N8N_PORT": str(port), "N8N_HOST": "127.0.0.1",
        "N8N_LISTEN_ADDRESS": "127.0.0.1", "N8N_PROTOCOL": "http", "N8N_WEBHOOK_URL": address + "/",
        "DB_TYPE": "sqlite", "N8N_DEFAULT_BINARY_DATA_MODE": "filesystem",
        "N8N_USE_WORKFLOW_PUBLICATION_SERVICE": "false",
        "N8N_STORAGE_PATH": str(directory / "binary"),
        "N8N_DIAGNOSTICS_ENABLED": "false", "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
        "N8N_TEMPLATES_ENABLED": "false",
        "N8N_RUNNERS_BROKER_PORT": str(broker_port), "EXECUTIONS_DATA_PRUNE": "false",
    }
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "TMP", "TEMP") if key in os.environ}
    env.update(settings)
    queue = f"linkedin-fixture-{uuid4().hex}"
    postgres(schema)
    credentials = directory / "postgres-fixture.json"
    credentials.write_text(json.dumps([{
        "id": "linkedinFixturePg", "name": "LinkedIn fixture database", "type": "postgres",
        "data": {"host": "127.0.0.1", "port": int(os.environ.get("LINKEDIN_TEST_PG_PORT", "5432")),
                 "database": "linkedin_fixture", "user": "linkedin_fixture",
                 "password": os.environ["LINKEDIN_TEST_PG_PASSWORD"], "ssl": "disable"},
    }]))
    credentials.chmod(0o600)
    run_n8n(exe, env, "import:credentials", f"--input={credentials}")
    credentials.unlink()
    fixture = directory / "fixture.json"
    fixture.write_text(json.dumps([make_fixture(source, provider, queue)]))
    version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
    run_n8n(exe, env, "import:workflow", f"--input={fixture}")
    run_n8n(exe, env, "publish:workflow", f"--id={WORKFLOW_ID}")

    database = directory / ".n8n" / "database.sqlite"
    observed = []
    with running(exe, env, address, directory, "before-restart") as before:
        for scenario in (
            "approve", "approve-ugc", "deny", "missing-file", "wrong-receipt", "missing-receipt",
            "publisher-error", "claim-error", "writeback-error", "overlap-a", "overlap-b"
        ):
            row_id = "fixture-overlap" if scenario.startswith("overlap-") else f"fixture-{scenario}"
            rows[row_id] = "Pending"
            previous_images = stored_images(directory) if scenario == "missing-file" else set()
            poll(lambda: trigger(address, scenario), "registered fixture webhook", timeout=25)
            if get_event(events)[0] != "/image":
                raise RuntimeError("Expected one source download.")
            event, resume, image = get_event(events)
            if event != "/review" or image != IMAGE or not resume:
                raise RuntimeError("The reviewer did not receive the expected image and callback.")
            if not resume.startswith(address + "/webhook-waiting/"):
                raise RuntimeError("Refusing a callback outside the disposable instance.")
            execution_id = urlsplit(resume).path.rsplit("/", 1)[-1]
            poll(lambda: execution_status(database, execution_id, "waiting"), "durable waiting execution")
            observed.append((execution_id, resume, image, scenario))
            if scenario == "missing-file":
                new_images = stored_images(directory) - previous_images
                if len(new_images) != 1:
                    raise RuntimeError(f"Expected one newly stored fixture image, found {len(new_images)}.")
                next(iter(new_images)).rename(directory / "withheld-test-image.png")

    with running(exe, env, address, directory, "after-restart") as after:
        if before == after:
            raise RuntimeError("Expected separate server processes.")
        results = []
        for execution_id, resume, preview, scenario in observed[:-2]:
            decision = "no" if scenario == "deny" else "yes"
            if not execution_status(database, execution_id, "waiting"):
                raise RuntimeError("The execution was not waiting after restart.")
            callback = Request(resume, data=json.dumps({"approved": decision == "yes"}).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
            get(callback)
            result = {"execution_id": execution_id, "scenario": scenario, "decision": decision, "resumed": True,
                      "preview_sha256": hashlib.sha256(preview).hexdigest(), "publication_sha256": None}
            if scenario == "missing-file":
                poll(lambda: execution_status(database, execution_id, "error"), "missing image failure")
                error = execution_error(database, execution_id)
                if "The reviewed image could not be read." not in error or "Verify Reviewed Image Bytes" not in error:
                    raise RuntimeError("The guard did not report the unavailable reviewed image.")
                result.update(sink=None, blocked_at="Verify Reviewed Image Bytes")
            elif scenario == "deny":
                event, _, _ = get_event(events)
                if event != "/reject":
                    raise RuntimeError("A denied draft reached an unexpected endpoint.")
                poll(lambda: execution_status(database, execution_id, "success"), "denial execution")
                result.update(sink=event, writeback=False)
            elif scenario == "claim-error":
                event, _, fields = get_event(events)
                if event != "/claim" or json.loads(fields) != {"ID": f"fixture-{scenario}", "Status": "Publishing"}:
                    raise RuntimeError("The failed Sheets reservation did not match the source row.")
                poll(lambda: execution_status(database, execution_id, "error"), "reservation failure")
                if "Mark row Publishing" not in execution_error(database, execution_id):
                    raise RuntimeError("The failed execution did not stop at the reservation.")
                result.update(sink=None, blocked_at="Mark row Publishing", writeback=False)
            else:
                reserved, _, fields = get_event(events)
                if reserved != "/claim" or json.loads(fields) != {"ID": f"fixture-{scenario}", "Status": "Publishing"}:
                    raise RuntimeError("Missing or incorrect pre-publish reservation.")
                event, _, payload = get_event(events)
                if event != "/publish" or payload != preview:
                    raise RuntimeError("The publisher did not receive the reviewed image.")
                result.update(sink=event, publication_sha256=hashlib.sha256(payload).hexdigest())
                if scenario in {"wrong-receipt", "missing-receipt", "publisher-error"}:
                    hold, _, fields = get_event(events)
                    expected = {"ID": f"fixture-{scenario}", "Status": "Reconciliation Required"}
                    if hold != "/reconcile" or json.loads(fields) != expected:
                        raise RuntimeError("The uncertain publication did not hold the matching source row.")
                    poll(lambda: execution_status(database, execution_id, "error"), "uncertain publication")
                    if "LinkedIn returned no valid post reference" not in execution_error(database, execution_id):
                        raise RuntimeError("The receipt guard did not record the uncertain publication.")
                    result.update(writeback=False, blocked_at="LinkedIn receipt missing", reconciliation=expected)
                else:
                    writeback, _, fields = get_event(events)
                    if writeback != "/writeback" or json.loads(fields) != {
                        "ID": f"fixture-{scenario}", "Status": "Posted",
                        "LinkedIn URL": f"https://www.linkedin.com/feed/update/{RECEIPTS[scenario]}/",
                    }:
                        raise RuntimeError("The status or post reference was mapped incorrectly.")
                    if scenario == "writeback-error":
                        poll(lambda: execution_status(database, execution_id, "error"), "final writeback failure")
                        error = execution_error(database, execution_id)
                        if "Writeback sink" not in error or RECEIPTS[scenario] not in error:
                            raise RuntimeError("The error record did not preserve the publication receipt.")
                        result.update(writeback=False, post_urn=RECEIPTS[scenario], blocked_at="Writeback sink")
                    else:
                        poll(lambda: execution_status(database, execution_id, "success"), "successful writeback")
                        result.update(writeback=True, post_urn=RECEIPTS[scenario])
            if not events.empty():
                raise RuntimeError(f"Unexpected extra provider request after {scenario}.")
            expected_states = {
                "approve": "Posted", "approve-ugc": "Posted",
                "wrong-receipt": "Reconciliation Required", "missing-receipt": "Reconciliation Required",
                "publisher-error": "Reconciliation Required", "writeback-error": "Publishing",
            }
            row_status = rows[f"fixture-{scenario}"]
            if row_status != expected_states.get(scenario, "Pending"):
                raise RuntimeError(f"Unexpected stored row status after {scenario}: {row_status}")
            result["row_status"] = row_status
            results.append(result)
        competing = observed[-2:]
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(lambda item: get(Request(
                item[1], data=b'{"approved":true}', headers={"Content-Type": "application/json"}, method="POST"
            )), competing))
        if responses != [200, 200]:
            raise RuntimeError("The two competing approvals did not resume.")
        expected = ["/claim", "/publish", "/writeback"]
        delivered = [get_event(events) for _ in expected]
        if [event[0] for event in delivered] != expected or delivered[1][2] != IMAGE:
            raise RuntimeError("The competing approvals did not produce one reviewed publication.")
        if json.loads(delivered[0][2]) != {"ID": "fixture-overlap", "Status": "Publishing"} or rows["fixture-overlap"] != "Posted":
            raise RuntimeError("Competing approvals did not update the shared row exactly once.")
        winner = postgres(
            "SELECT execution_id FROM public.linkedin_publish_claim "
            "WHERE queue_key = :'queue' AND source_id = 'fixture-overlap';",
            queue=queue,
        )
        ids = {item[0] for item in competing}
        if winner not in ids:
            raise RuntimeError("The database did not persist exactly one winning execution ID.")
        loser = next(iter(ids - {winner}))
        poll(lambda: execution_status(database, winner, "success"), "winning publication")
        poll(lambda: execution_status(database, loser, "error"), "blocked overlapping execution")
        if "LinkedIn publication claim was not acquired" not in execution_error(database, loser) or not events.empty():
            raise RuntimeError("The competing execution did not stop before any provider call.")

    return {"n8n_version": version, "source_sha256": hashlib.sha256(source).hexdigest(),
            "binary_storage": "filesystem", "server_restarts": 1, "scenarios": results,
            "overlap": {"attempts": 2, "persisted_claims": 1, "publish_requests": 1,
                        "winning_execution": winner, "blocked_execution": loser, "row_status": "Posted"},
            "scope": "Native n8n and PostgreSQL. Telegram, LinkedIn and Sheets were loopback fixtures."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n8n", default="n8n")
    parser.add_argument("--workflow", type=Path, default=Path("workflows/22-social-media-post-automation/workflow.json"))
    args = parser.parse_args()
    exe = shutil.which(args.n8n)
    if not exe:
        parser.error("Install n8n or pass its executable using --n8n.")
    if not shutil.which("psql") or not os.environ.get("LINKEDIN_TEST_PG_PASSWORD"):
        parser.error("Install psql and supply the disposable localhost PostgreSQL fixture password.")
    schema = args.workflow.with_name("publish-claims.sql").read_text()
    events, rows = Queue(), {}
    with tempfile.TemporaryDirectory(prefix="n8n-reviewed-media-") as temp, loopback_provider(events, rows) as provider:
        print(json.dumps(run(exe, args.workflow.read_bytes(), Path(temp), provider, events, rows, schema), indent=2))


if __name__ == "__main__":
    main()
