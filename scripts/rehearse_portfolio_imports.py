"""Check public workflow imports and run the manual draft flows in n8n."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


REPOSITORY = Path(__file__).resolve().parents[1]
WORKFLOWS = (
    "examples/landbot-qa-webhook/workflow.json",
)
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


def check_imports():
    expected = {path: read_json(REPOSITORY / path) for path in (*WORKFLOWS, *DRAFTS)}
    with tempfile.TemporaryDirectory(prefix="n8n-portfolio-import-") as folder:
        workspace = Path(folder)
        imports = workspace / "imports"
        imports.mkdir()
        for path, workflow in expected.items():
            assert_inactive_and_credential_free(workflow)
            shutil.copyfile(REPOSITORY / path, imports / Path(path).name)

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
            results.append(record)
    return results


if __name__ == "__main__":
    print(json.dumps({"scope": "n8n imports and manual draft execution", "cases": check_imports()}, indent=2))
