"""Run the exported uptime workflow on n8n against a loopback fixture."""

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tempfile
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread


@contextmanager
def fixture(requests, alerts):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            self.send_response({"/healthy": 200, "/unavailable": 503}.get(self.path, 404))
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b"{}")

        def do_POST(self):
            if self.path != "/alerts":
                self.send_error(404)
                return
            alerts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"recorded":true}')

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


def make_workflow(source, workflow_id, domain, origin):
    workflow = json.loads(source)
    workflow["id"] = workflow_id
    nodes = {node["name"]: node for node in workflow["nodes"]}
    trigger = nodes["Execute Workflow Trigger"]
    trigger.update(type="n8n-nodes-base.manualTrigger", typeVersion=1, parameters={})
    # Keep the input node name available to the export's original classifier.
    trigger["name"] = "Start fixture"
    workflow["connections"]["Start fixture"] = {"main": [[{
        "node": "Execute Workflow Trigger", "type": "main", "index": 0,
    }]]}
    workflow["nodes"].append({
        "id": "bcc966b4-0e27-48f8-b935-520988520f66", "name": "Execute Workflow Trigger",
        "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [-200, 0],
        "parameters": {"jsCode": "return [{json: " + json.dumps({"Website_ID": workflow_id, "Domain": domain}) + "}];"},
    })
    alert = nodes["Log Downtime Alert"]
    fields = alert["parameters"]["columns"]["value"]
    alert.update(type="n8n-nodes-base.httpRequest", typeVersion=4.5, parameters={
        "method": "POST", "url": f"{origin}/alerts", "sendBody": True, "options": {"timeout": 3000},
        "bodyParameters": {"parameters": [{"name": key, "value": value} for key, value in fields.items()]},
    })
    alert.pop("credentials", None)
    return workflow


def run_n8n(exe, env, *args):
    result = subprocess.run([exe, *args], env=env, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise RuntimeError(result.stderr[-1200:] or result.stdout[-1200:])
    if args[0] == "execute" and "\n{" not in "\n" + result.stdout:
        raise RuntimeError(f"n8n returned no execution JSON: {result.stderr[-1200:]} {result.stdout[-1200:]}")
    return result.stdout


def node_output(result, name):
    runs = result.get("data", result)["resultData"]["runData"][name]
    return runs[-1]["data"]["main"][0][0]["json"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n8n", default="n8n", help="n8n executable")
    parser.add_argument("--workflow", type=Path, default=Path("workflows/16-uptime-monitor/workflow.json"))
    args = parser.parse_args()
    exe = shutil.which(args.n8n)
    if not exe:
        parser.error("Install n8n first or pass its executable with --n8n.")
    source = args.workflow.read_bytes()
    requests, alerts, observations = [], [], []
    with tempfile.TemporaryDirectory(prefix="n8n-uptime-") as directory, fixture(requests, alerts) as origin:
        with socket.socket() as broker:
            broker.bind(("127.0.0.1", 0))
            broker_port = str(broker.getsockname()[1])
        env = {**os.environ, "N8N_USER_FOLDER": directory, "N8N_DIAGNOSTICS_ENABLED": "false",
               "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
               "N8N_LOG_LEVEL": "info", "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": broker_port,
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        case_file = Path(directory) / "workflow.json"
        cases = [("healthy", "/healthy", "Up", 200), ("unavailable", "/unavailable", "Down", 503),
                 ("missing-domain", "", "Unknown", None)]
        for case, path, expected, code in cases:
            workflow_id = f"uptime-{case}"
            domain = origin + path if path else ""
            case_file.write_text(json.dumps([make_workflow(source, workflow_id, domain, origin)]))
            run_n8n(exe, env, "import:workflow", f"--input={case_file}")
            output = run_n8n(exe, env, "execute", f"--id={workflow_id}", "--rawOutput")
            lines = output.strip().splitlines()
            start = lines.index("{")
            result = json.loads("\n".join(lines[start:]))
            node = "Classify Status" if path else "Status Skipped"
            actual = node_output(result, node)
            if actual["status"] != expected or actual.get("status_code") != code:
                raise RuntimeError(f"Unexpected outcome for {case}: {actual['status']}")
            observations.append({"scenario": case, "status": actual["status"], "http_status": code})
    if requests != ["/healthy", "/unavailable"] or len(alerts) != 1:
        raise RuntimeError(f"Expected two fixture site checks and one alert, got {requests} and {len(alerts)} alerts.")
    alert = alerts[0]
    if (alert["Website_ID"], alert["Alert_Type"], alert["Severity"], alert["Message"]) != (
        "uptime-unavailable", "Uptime", "Critical", "Site is down (HTTP 503)",
    ):
        raise RuntimeError("Downtime alert mapped incorrectly.")
    print(json.dumps({
        "n8n_version": version, "source_sha256": hashlib.sha256(source).hexdigest(),
        "environment": "local n8n and loopback HTTP fixtures",
        "simulated_boundaries": ["manual fixture input", "loopback alert sink in place of Google Sheets"],
        "observations": observations, "site_checks": requests,
        "alerts": [{k: alert[k] for k in ("Website_ID", "Alert_Type", "Severity", "Message")}],
    }, indent=2))


if __name__ == "__main__":
    main()
