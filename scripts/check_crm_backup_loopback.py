"""Loopback-only native authentication and multipart integrity rehearsal.

The public export is unchanged. A disposable clone replaces Drive with a
local byte verifier. No provider credentials, real backups or external calls.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/crm-backup-file-receiver/workflow.json"
ID = "BackupLoopback01"
HEADER = "X-Backup-Fixture-Key"
TERMINAL = "Verify synthetic file"
FIXTURE = {"fixtureOnly": True, "records": [{"id": "fixture-01", "value": "test"}]}
PAYLOAD = (json.dumps(FIXTURE, sort_keys=True) + "\n").encode()
FILENAME = "synthetic-backup.json"

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])

def cli(env, *args):
    p = subprocess.run(["n8n", *args], env=env, capture_output=True, text=True, timeout=120)
    if p.returncode:
        # Never output CLI logs that might contain ephemeral credential material.
        raise RuntimeError("n8n CLI failed: " + args[0])
    return p.stdout

def request(url, token=None, file=True, method="POST"):
    boundary = "FixtureMultipartBoundary"
    parts = [f"--{boundary}\r\nContent-Disposition: form-data; name=\"fixtureOnly\"\r\n\r\ntrue\r\n".encode()]
    if file:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{FILENAME}\"\r\nContent-Type: application/json\r\n\r\n".encode() + PAYLOAD + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    headers = {"Content-Type": "multipart/form-data; boundary=" + boundary}
    if token is not None:
        headers[HEADER] = token
    req = Request(url, data=b"".join(parts) if method == "POST" else None, headers=headers, method=method)
    try:
        with urlopen(req, timeout=15) as response:
            response.read()
            return response.status
    except HTTPError as error:
        return error.code

def rows(db):
    with sqlite3.connect(db, timeout=10) as c:
        return c.execute("""SELECT e.id, e.status, d.data
            FROM execution_entity e JOIN execution_data d ON d.executionId=e.id
            WHERE e.workflowId=? ORDER BY e.id""", (ID,)).fetchall()

def terminal_result(raw, env):
    # n8n stores execution data using flatted; decode with the pinned runtime.
    js = "const fs=require('fs');const f=require('flatted');const d=f.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(d.resultData));"
    proc = subprocess.run(["node", "-e", js], input=raw, capture_output=True, text=True,
                          env=env, timeout=20, cwd=env["N8N_FIXTURE_MODULE_ROOT"])
    if proc.returncode:
        raise RuntimeError("Could not decode saved execution")
    return json.loads(proc.stdout)

def wait_finished(db, count):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        found = rows(db)
        if len(found) >= count and all(row[1] in ("success", "error", "crashed") for row in found):
            assert len(found) == count
            return found
        time.sleep(.25)
    raise RuntimeError("Expected terminal execution did not finish")

def main():
    raw = SOURCE.read_bytes()
    source = json.loads(raw)
    assert source["active"] is False and not source.get("pinData")
    assert len(source["nodes"]) == 2 and all(not n.get("credentials") for n in source["nodes"])
    trigger, drive = source["nodes"]
    assert trigger["type"] == "n8n-nodes-base.webhook"
    p = trigger["parameters"]
    assert (p["httpMethod"], p["authentication"], p["responseMode"]) == ("POST", "headerAuth", "onReceived")
    assert drive["type"] == "n8n-nodes-base.googleDrive"
    assert drive["parameters"]["inputDataFieldName"] == "file"
    assert drive["parameters"]["driveId"]["value"] == "REPLACE_WITH_TEST_DRIVE_ID"
    assert drive["parameters"]["folderId"]["value"] == "REPLACE_WITH_TEST_FOLDER_ID"
    reports = []
    with tempfile.TemporaryDirectory(prefix="backup-loopback-") as directory:
        workspace = Path(directory)
        port, broker = free_port(), free_port()
        while broker == port:
            broker = free_port()
        module_root = Path(shutil.which("n8n")).resolve().parents[2]
        env = {**os.environ, "N8N_USER_FOLDER": directory, "DB_TYPE": "sqlite",
               "N8N_HOST": "127.0.0.1", "N8N_LISTEN_ADDRESS": "127.0.0.1",
               "N8N_PORT": port, "N8N_PROTOCOL": "http", "N8N_SECURE_COOKIE": "false",
               "N8N_DIAGNOSTICS_ENABLED": "false", "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
               "N8N_TEMPLATES_ENABLED": "false", "N8N_LOG_LEVEL": "error",
               "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": broker,
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
               "EXECUTIONS_DATA_SAVE_ON_SUCCESS": "all", "EXECUTIONS_DATA_SAVE_ON_ERROR": "all",
               "N8N_FIXTURE_MODULE_ROOT": str(module_root),
               "N8N_ENCRYPTION_KEY": secrets.token_hex(32)}
        version = cli(env, "--version").strip().splitlines()[-1]
        assert version == "2.50.6"
        token = secrets.token_hex(32)
        cid = "BackupLocalAuth1"
        credential = {"id": cid, "name": "Ephemeral fixture header", "type": "httpHeaderAuth",
                      "data": {"name": HEADER, "value": token}}
        cred_file = workspace / "credential.json"
        fd = os.open(cred_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump([credential], f)
        cli(env, "import:credentials", f"--input={cred_file}")
        cred_file.unlink()
        clone = copy.deepcopy(source)
        clone.update(id=ID, name="Synthetic backup loopback fixture", active=False)
        clone["nodes"][0]["credentials"] = {"httpHeaderAuth": {"id": cid, "name": credential["name"]}}
        clone["nodes"][1] = {"id": drive["id"], "name": TERMINAL,
            "type": "n8n-nodes-base.code", "typeVersion": 2, "position": drive["position"],
            "parameters": {"jsCode": """const item = $input.first();
if (!item.binary || !item.binary.file) throw new Error('Fixture file missing');
const bytes = await this.helpers.getBinaryDataBuffer(0, 'file');
return [{json:{fileName:item.binary.file.fileName, byteLength:bytes.length, contentHex:bytes.toString('hex'), fixtureOnly:true}}];"""}}
        clone["connections"][trigger["name"]]["main"][0][0]["node"] = TERMINAL
        assert clone["nodes"][0]["parameters"] == p
        assert [n["type"] for n in clone["nodes"]] == ["n8n-nodes-base.webhook", "n8n-nodes-base.code"]
        path = workspace / "flow.json"
        path.write_text(json.dumps([clone]))
        cli(env, "import:workflow", f"--input={path}")
        cli(env, "publish:workflow", f"--id={ID}")
        db = workspace / ".n8n/database.sqlite"
        server = subprocess.Popen(["n8n", "start"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    raise RuntimeError("Disposable n8n server exited")
                try:
                    with urlopen(base + "/healthz/readiness", timeout=2) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    time.sleep(.5)
            else:
                raise RuntimeError("Disposable n8n did not become ready")
            url = base + "/webhook/" + p["path"]
            for label, auth, method in [("missing_header", None, "POST"),
                                        ("invalid_header", "invalid-fixture-token", "POST"),
                                        ("wrong_method", token, "GET")]:
                status = request(url, auth, method=method)
                assert 400 <= status < 500, (label, status)
                reports.append({"case": label, "http_status": status, "status": "passed"})
            time.sleep(.75)
            assert not rows(db), "Rejected requests must not create executions"
            for row in reports:
                row["execution_created"] = False
            status = request(url, token)
            assert 200 <= status < 300, ("valid_multipart", status)
            executed = wait_finished(db, 1)[0]
            assert executed[1] == "success", "Valid request did not complete"
            result = terminal_result(executed[2], env)
            assert result["lastNodeExecuted"] == TERMINAL
            output = result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            received = bytes.fromhex(output["contentHex"])
            assert output["fileName"] == FILENAME and output["byteLength"] == len(PAYLOAD)
            assert received == PAYLOAD and output["fixtureOnly"] is True
            digest = hashlib.sha256(received).hexdigest()
            assert digest == hashlib.sha256(PAYLOAD).hexdigest()
            reports.append({"case": "authenticated_multipart_integrity", "http_status": status,
                            "status": "passed", "execution_status": "success", "filename": FILENAME,
                            "byte_length": len(received), "sha256": digest, "exact_bytes_match": True})
            restored = workspace / "restored-fixture.json"
            restored.write_bytes(received)
            assert json.loads(restored.read_bytes()) == FIXTURE
            assert hashlib.sha256(restored.read_bytes()).hexdigest() == digest
            reports.append({"case": "local_fixture_recovery", "status": "passed",
                            "json_matches": True, "sha256_matches": True})
            status = request(url, token, file=False)
            assert 200 <= status < 300, ("missing_file", status)
            executed = wait_finished(db, 2)[1]
            assert executed[1] == "error", "Missing file must fail terminal verification"
            result = terminal_result(executed[2], env)
            assert result["lastNodeExecuted"] == TERMINAL
            assert "Fixture file missing" in result["error"]["message"]
            reports.append({"case": "missing_file_acknowledged_but_failed", "status": "passed",
                            "http_status": status, "execution_status": "error",
                            "expected_terminal_error": "Fixture file missing"})
        finally:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
    assert SOURCE.read_bytes() == raw
    print(json.dumps({"scope": "Disposable loopback webhook; local synthetic byte verifier and JSON recovery, no Drive or CRM",
                      "n8n_version": version, "source_sha256": hashlib.sha256(raw).hexdigest(),
                      "source_unchanged": True, "source_inactive": True, "cases": reports}, indent=2))

if __name__ == "__main__":
    main()
