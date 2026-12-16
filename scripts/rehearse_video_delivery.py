"""Exercise the inactive video export against a disposable loopback API."""

from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import shutil
import tempfile

from rehearse_uptime import run_n8n

EXPORT = Path("workflows/05-ai-video-generation/workflow.json")
CREATE = "Veo 3 Fast API Processor"
POLL = "API Request: Check Task Status"
EVALUATE = "Evaluate Prediction Status"
DOWNLOAD = "Download Video"
UPLOAD = "Upload File to Google Drive"
SUCCESS = "Send an email : Video Link"
TASK_FAILURE = "Send Email: API Error - Task Failed"
NO_ID = "Send Email: API Error - Task ID Missing"
PROMPT = 'A model of a tower with the caption "Marina"'
TASK_ID = "fixture-task-12"
OUTPUT = "https://media.example.invalid/fixture.mp4"
VIDEO = bytes.fromhex("000000186674797069736f6d0000000069736f6d61766331")

# Expected notification path, status request count and media request count.
CASES = {
    "queued-then-ready": (SUCCESS, 2, 1),
    "creation-without-id": (NO_ID, 0, 0),
    "completed-without-id": (TASK_FAILURE, 1, 0),
    "different-task": (TASK_FAILURE, 1, 0),
    "pending-limit": (TASK_FAILURE, 5, 0),
    "canceled": (TASK_FAILURE, 1, 0),
    "invalid-media": (TASK_FAILURE, 1, 1),
    "upload-without-id": (TASK_FAILURE, 1, 1),
}


@contextmanager
def fixture(state):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, media_type, body):
            self.send_response(status)
            self.send_header("Content-Type", media_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def reply_json(self, body):
            self.reply(200, "application/json", json.dumps(body).encode())

        def do_POST(self):
            if self.path != "/task":
                self.reply(404, "text/plain", b"Unknown fixture endpoint")
                return
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["prompt_round_tripped"] = data.get("input", {}).get("prompt") == PROMPT
            payload = {} if state["case"] == "creation-without-id" else {"id": TASK_ID}
            self.reply_json(payload)

        def do_GET(self):
            case = state["case"]
            if self.path == f"/status/{TASK_ID}":
                state["polls"] += 1
                response = {"id": TASK_ID, "status": "succeeded", "output": [OUTPUT]}
                if case == "completed-without-id":
                    response.pop("id")
                elif case == "different-task":
                    response["id"] = "fixture-other-task"
                elif case == "pending-limit" or (case == "queued-then-ready" and state["polls"] == 1):
                    response["status"] = "processing"
                elif case == "canceled":
                    response["status"] = "canceled"
                self.reply_json(response)
                return
            if self.path == "/fixture.mp4":
                state["downloads"] += 1
                if case == "invalid-media":
                    self.reply(200, "text/plain", b"not a video")
                else:
                    self.reply(200, "video/mp4", VIDEO)
                return
            self.reply(404, "text/plain", b"Unknown fixture endpoint")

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


def fixture_workflow(export, case, origin):
    workflow = json.loads(export)
    nodes = {node["name"]: node for node in workflow["nodes"]}
    workflow["id"] = f"video-fixture-{case}"
    workflow["active"] = False
    workflow["connections"]["Start fixture"] = {"main": [[{
        "node": "On form submission", "type": "main", "index": 0,
    }]]}
    workflow["nodes"].append({
        "id": "ddb1286b-1786-4450-8cd8-6e4997fdedf0", "name": "Start fixture",
        "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1,
        "position": [-600, 0], "parameters": {},
    })
    nodes["On form submission"].update(
        type="n8n-nodes-base.code", typeVersion=2,
        parameters={"jsCode": "return [{json: " + json.dumps({"Prompt": PROMPT}) + "}];"},
    )
    for name in ("Wait for API Response", "Wait for Task to Complete", SUCCESS, TASK_FAILURE, NO_ID):
        nodes[name].update(type="n8n-nodes-base.noOp", typeVersion=1, parameters={})
    for name, url in (
        (CREATE, origin + "/task"),
        (POLL, "={{ '" + origin + "/status/' + $('" + CREATE + "').first().json.id }}"),
        (DOWNLOAD, origin + "/fixture.mp4"),
    ):
        parameters = nodes[name]["parameters"]
        for key in ("authentication", "genericAuthType", "sendHeaders", "headerParameters"):
            parameters.pop(key, None)
        parameters["url"] = url
    code = nodes[EVALUATE]["parameters"]["jsCode"]
    if code.count("REPLACE_WITH_VIDEO_DOWNLOAD_HOST") != 1:
        raise RuntimeError("The allowed media host placeholder changed")
    nodes[EVALUATE]["parameters"]["jsCode"] = code.replace(
        "REPLACE_WITH_VIDEO_DOWNLOAD_HOST", "media.example.invalid",
    )
    upload_result = {} if case == "upload-without-id" else {"id": "fixture-drive-id"}
    nodes[UPLOAD].update(
        type="n8n-nodes-base.code", typeVersion=2,
        parameters={"jsCode": "return [{json: " + json.dumps(upload_result) + "}];"},
    )
    expected_http_names = {CREATE, POLL, DOWNLOAD}
    allowed_types = {
        "n8n-nodes-base.manualTrigger", "n8n-nodes-base.code", "n8n-nodes-base.noOp",
        "n8n-nodes-base.httpRequest", "n8n-nodes-base.if", "n8n-nodes-base.switch",
        "n8n-nodes-base.stickyNote",
    }
    for node in workflow["nodes"]:
        node.pop("credentials", None)
        if node["type"] not in allowed_types:
            raise RuntimeError(f"Unexpected external node in fixture: {node['name']}")
        if node["type"] == "n8n-nodes-base.httpRequest":
            if node["name"] not in expected_http_names or f"{origin}/" not in node["parameters"]["url"]:
                raise RuntimeError("An HTTP node is outside the loopback fixture")
    return workflow


def result_data(output):
    lines = output.strip().splitlines()
    result = json.loads("\n".join(lines[lines.index("{"):]))
    return result.get("data", result)["resultData"]


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    exported = EXPORT.read_bytes()
    state = {}
    reports = []
    with tempfile.TemporaryDirectory(prefix="n8n-video-rehearsal-") as folder, fixture(state) as origin:
        env = {
            **os.environ,
            "N8N_USER_FOLDER": folder,
            "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
            "N8N_TEMPLATES_ENABLED": "false",
            "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
        }
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        workflows = [fixture_workflow(exported, case, origin) for case in CASES]
        prepared = Path(folder) / "fixtures.json"
        prepared.write_text(json.dumps(workflows))
        run_n8n(exe, env, "import:workflow", f"--input={prepared}")
        for (case, (route, polls, downloads)), workflow in zip(CASES.items(), workflows, strict=True):
            state.update(case=case, polls=0, downloads=0, prompt_round_tripped=False)
            result = result_data(run_n8n(exe, env, "execute", f"--id={workflow['id']}", "--rawOutput"))
            run = result["runData"]
            expected_upload = case in {"queued-then-ready", "upload-without-id"}
            observed_routes = set(run) & {SUCCESS, TASK_FAILURE, NO_ID}
            if (
                result.get("error") or observed_routes != {route}
                or state["polls"] != polls or state["downloads"] != downloads
                or not state["prompt_round_tripped"] or (UPLOAD in run) != expected_upload
            ):
                raise RuntimeError(f"Unexpected result for {case}: {observed_routes}, {state}, nodes={list(run)}")
            reports.append({
                "case": case, "route": route, "status_checks": polls,
                "media_requests": downloads, "simulated_upload_reached": expected_upload,
            })
    print(json.dumps({
        "scope": "Native n8n HTTP and routing nodes, loopback provider and media, simulated Drive and email, waits bypassed",
        "n8n_version": version,
        "workflow_sha256": sha256(exported).hexdigest(),
        "cases": reports,
    }, indent=2))


if __name__ == "__main__":
    main()
