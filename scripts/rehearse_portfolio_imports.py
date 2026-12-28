"""Check public workflow imports and run the manual draft flows in n8n."""

from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, ProxyHandler, Request


REPOSITORY = Path(__file__).resolve().parents[1]
WEBHOOK_WORKFLOW = "examples/landbot-qa-webhook/workflow.json"
TOPIC_WORKFLOW = "examples/ai-editorial-topic-queue/workflow.json"
WORKFLOWS = (WEBHOOK_WORKFLOW, TOPIC_WORKFLOW)
DRAFTS = {
    "examples/dpd-organic-social/week-two-draft-review.json": 11,
    "examples/dpd-organic-social/pinterest-instagram-draft-review.json": 10,
    "examples/dpd-organic-social/linkedin-organic-draft-queue.json": 7,
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_n8n(*args, env):
    subprocess.run(["n8n", *args], env=env, check=True, stdout=sys.stderr, timeout=120)


def assert_inactive_and_credential_free(workflow):
    if workflow.get("active") is not False:
        raise ValueError(f"{workflow['name']} must be inactive")
    if any(node.get("credentials") for node in workflow["nodes"]):
        raise ValueError(f"{workflow['name']} contains credentials")


def node_configuration(workflow):
    return {
        node["name"]: (node["type"], node["typeVersion"], node["parameters"])
        for node in workflow["nodes"]
    }


def verify_draft_run(workflow, count, env):
    if [node["type"] for node in workflow["nodes"]] != [
        "n8n-nodes-base.manualTrigger",
        "n8n-nodes-base.code",
    ]:
        raise ValueError("Draft execution requires a manual trigger and one Code node")
    completed = subprocess.run(
        ["n8n", "execute", "--id", workflow["id"], "--rawOutput"],
        check=True,
        env={**env, "N8N_LOG_LEVEL": "info"},
        stdout=subprocess.PIPE,
        text=True,
        timeout=120,
    )
    # n8n can write startup notices before the raw execution JSON.
    lines = completed.stdout.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == "{"), None)
    if start is None:
        raise ValueError(f"No execution JSON for {workflow['name']}: {completed.stdout[:700]}")
    output, _ = json.JSONDecoder().raw_decode("\n".join(lines[start:]).lstrip())
    result = output["data"]["resultData"]
    terminal = workflow["nodes"][1]["name"]
    if result.get("error") or result.get("lastNodeExecuted") != terminal:
        raise ValueError(f"Draft execution did not complete: {workflow['name']}")
    rows = [item["json"] for item in result["runData"][terminal][0]["data"]["main"][0]]
    ids = [row.get("draftId") or row.get("id") for row in rows]
    urls = [row["trackedUrl"] for row in rows]
    if len(rows) != count or None in ids or len(set(ids)) != count or len(set(urls)) != count:
        raise ValueError(f"Unexpected draft count or duplicate data: {workflow['name']}")
    if any(
        row["approvalStatus"] != "PENDING_HUMAN_APPROVAL"
        or row["publishEnabled"] is not False
        for row in rows
    ):
        raise ValueError(f"Draft was not held for approval: {workflow['name']}")
    return {"status": "passed", "items": count, "held_for_approval": count}


def verify_webhook_run(workflow, workspace, env):
    if [node["type"] for node in workflow["nodes"]] != ["n8n-nodes-base.webhook"]:
        raise ValueError("Only the single-node QA receiver can be activated in this test")
    node = workflow["nodes"][0]
    if node["parameters"]["httpMethod"] != "POST" or workflow["connections"]:
        raise ValueError("Expected a POST receiver with no downstream connections")

    body = {
        "marker": "LB-QA-PORTFOLIO-CI",
        "name": "Synthetic Property Enquiry",
        "email": "qa@example.invalid",
        "phone": "+12025550146",
        "source": "landbot-qa-form",
    }
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    address = f"http://127.0.0.1:{port}"
    local_env = {
        **env,
        "N8N_HOST": "127.0.0.1",
        "N8N_LISTEN_ADDRESS": "127.0.0.1",
        "N8N_PORT": str(port),
        "N8N_PROTOCOL": "http",
        "N8N_LOG_LEVEL": "info",
        "EXECUTIONS_DATA_SAVE_ON_SUCCESS": "all",
    }
    run_n8n("publish:workflow", f"--id={workflow['id']}", env=local_env)
    client = build_opener(ProxyHandler({}))
    log_path = workspace / "receiver.log"
    with log_path.open("w+", encoding="utf-8") as log:
        server = subprocess.Popen(
            ["n8n", "start"], env=local_env, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            wait_for_webhook_server(server, client, address)
            db = workspace / ".n8n" / "database.sqlite"
            registered = wait_for_webhook_registration(db, workflow["id"])
            url = f"{address}/webhook/{registered}"
            request = Request(
                url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
            )
            for _ in range(2):
                with client.open(request, timeout=10) as response:
                    if response.status != 200 or json.load(response) != {"message": "Workflow was started"}:
                        raise ValueError("Unexpected n8n webhook acknowledgement")
            try:
                with client.open(url, timeout=10):
                    raise ValueError("QA POST webhook unexpectedly accepted GET")
            except HTTPError as error:
                if error.code != 404:
                    raise

            verify_recorded_webhooks(db, workflow["id"], node["name"], body)
        except (OSError, ValueError):
            log.seek(0)
            print(log.read()[-3000:], file=sys.stderr)
            raise
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
    return {"status": "passed", "post_status": 200, "get_status": 404, "exact_payloads": 2}


def wait_for_webhook_server(server, client, address):
    for _ in range(80):
        if server.poll() is not None:
            raise ValueError("Disposable n8n exited before the webhook test")
        try:
            with client.open(f"{address}/healthz/readiness", timeout=2):
                return
        except URLError:
            time.sleep(0.5)
    raise ValueError("Timed out waiting for disposable n8n")


def wait_for_webhook_registration(path, workflow_id):
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
        for _ in range(60):
            routes = db.execute(
                "SELECT webhookPath FROM webhook_entity WHERE workflowId = ? AND method = 'POST'",
                (workflow_id,),
            ).fetchall()
            if len(routes) == 1:
                return routes[0][0].lstrip("/")
            time.sleep(0.25)
        state = db.execute(
            "SELECT active, activeVersionId FROM workflow_entity WHERE id = ?", (workflow_id,)
        ).fetchone()
    raise ValueError(f"Disposable webhook registration did not finish: workflow state {state}")


def verify_recorded_webhooks(path, workflow_id, node_name, expected):
    query = """
        SELECT d.data
        FROM execution_entity AS e JOIN execution_data AS d ON d.executionId = e.id
        WHERE e.workflowId = ? AND e.status = 'success'
        ORDER BY e.id
    """
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
        for _ in range(40):
            executions = db.execute(query, (workflow_id,)).fetchall()
            if len(executions) >= 2:
                break
            time.sleep(0.25)
    if len(executions) != 2:
        raise ValueError(f"Expected two successful webhook executions, got {len(executions)}")
    for (serialized,) in executions:
        # n8n stores execution data as a flatted reference table.
        values = json.loads(serialized)
        current = values[0]
        for key in ("resultData", "runData", node_name, 0, "data", "main", 0, 0, "json", "body"):
            ref = current[key]
            current = values[int(ref)] if isinstance(ref, str) else ref
        received = {key: values[int(ref)] if isinstance(ref, str) else ref for key, ref in current.items()}
        if received != expected:
            raise ValueError("Recorded webhook payload differs from the synthetic POST")


def verify_topic_queue():
    project = REPOSITORY / "examples/ai-editorial-topic-queue"
    completed = subprocess.run(
        ["node", str(project / "test-topic-queue.mjs")],
        check=True, stdout=subprocess.PIPE, text=True, timeout=30,
    )
    report = json.loads(completed.stdout)
    archived = read_json(project / "validation.json")
    if (
        report["workflow_sha256"] != archived["workflow_sha256"]
        or report["passed"] != archived["passed"]
        or report["failed"] != 0
        or report["results"] != archived["results"]
    ):
        raise ValueError("Editorial topic queue regression or evidence fingerprint mismatch")
    return report


def check_imports():
    expected = {path: read_json(REPOSITORY / path) for path in (*WORKFLOWS, *DRAFTS)}
    with tempfile.TemporaryDirectory(prefix="n8n-portfolio-import-") as folder:
        workspace = Path(folder)
        imports = workspace / "imports"
        imports.mkdir()
        for index, (path, workflow) in enumerate(expected.items()):
            assert_inactive_and_credential_free(workflow)
            # Multiple public examples have the basename workflow.json.
            shutil.copyfile(REPOSITORY / path, imports / f"{index:02d}-{Path(path).name}")

        env = {
            **os.environ,
            "DB_TYPE": "sqlite",
            "N8N_USER_FOLDER": str(workspace),
            "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_LOG_LEVEL": "error",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
        }
        exported = workspace / "round-trip.json"
        run_n8n("import:workflow", "--separate", f"--input={imports}", env=env)
        run_n8n("export:workflow", "--all", f"--output={exported}", env=env)
        actual = {workflow["name"]: workflow for workflow in read_json(exported)}

        if set(actual) != {workflow["name"] for workflow in expected.values()}:
            raise ValueError("Exported workflow names differ from the imported set")

        results = []
        for path, source in expected.items():
            exported = actual[source["name"]]
            assert_inactive_and_credential_free(exported)
            if node_configuration(source) != node_configuration(exported):
                raise ValueError(f"Node configuration changed during import: {path}")
            if source["connections"] != exported["connections"]:
                raise ValueError(f"Connections changed during import: {path}")
            record = {"path": path, "name": source["name"], "status": "passed"}
            if path in DRAFTS:
                record["draft_execution"] = verify_draft_run(exported, DRAFTS[path], env)
            elif path == WEBHOOK_WORKFLOW:
                record["webhook_execution"] = verify_webhook_run(exported, workspace, env)
            elif path == TOPIC_WORKFLOW:
                record["local_code_fixtures"] = verify_topic_queue()
            else:
                raise ValueError(f"No verification policy for {path}")
            results.append(record)
    return results


if __name__ == "__main__":
    print(json.dumps({"scope": "n8n imports, social draft execution, loopback webhook receipt, and editorial topic queue code fixtures", "cases": check_imports()}, indent=2))
