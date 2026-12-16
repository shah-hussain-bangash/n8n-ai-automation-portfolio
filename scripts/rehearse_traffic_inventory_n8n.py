"""Run the exported traffic inventory guard in isolated n8n with synthetic rows."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from rehearse_uptime import run_n8n

WORKFLOW = Path("workflows/19-master-traffic-orchestrator/workflow.json")
GUARD = "Validate Active Website IDs"


def make_fixture(guard, case, rows):
    trigger = {
        "id": "6a00203e-0a8f-4785-9fee-f466acf091a1",
        "name": "Start",
        "type": "n8n-nodes-base.manualTrigger",
        "typeVersion": 1,
        "position": [-600, 0],
        "parameters": {},
    }
    source = {
        "id": "b8561ebc-e55b-47fd-8188-9483106a5161",
        "name": "Synthetic inventory",
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": [-400, 0],
        "parameters": {
            "jsCode": f"return {json.dumps([{'json': row} for row in rows])};"
        },
    }
    route = {"Start": source["name"], source["name"]: GUARD}
    return {
        "id": case,
        "name": case,
        "active": False,
        "nodes": [trigger, source, guard],
        "connections": {
            name: {"main": [[{"node": target, "type": "main", "index": 0}]]}
            for name, target in route.items()
        },
        "settings": {"executionOrder": "v1"},
    }


def check_result(exe, env, case, rows, expected_error):
    try:
        output = run_n8n(exe, env, "execute", f"--id={case}", "--rawOutput")
    except RuntimeError as error:
        if expected_error and expected_error in str(error):
            return
        raise

    lines = output.strip().splitlines()
    result = json.loads("\n".join(lines[lines.index("{"):]))
    data = result.get("data", result)["resultData"]
    if expected_error:
        if expected_error not in data.get("error", {}).get("message", ""):
            raise RuntimeError(f"Unexpected n8n rejection for {case}")
        return

    received = data["runData"][GUARD][0]["data"]["main"][0]
    if [item["json"] for item in received] != rows:
        raise RuntimeError(f"n8n changed the valid inventory in {case}")


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    body = WORKFLOW.read_bytes()
    exported = json.loads(body)
    guard = next(node for node in exported["nodes"] if node["name"] == GUARD)
    if guard["type"] != "n8n-nodes-base.code" or guard.get("credentials"):
        raise RuntimeError("Expected a standalone Code node without credentials.")

    rows = [{"Website_ID": index, "Domain": "example.invalid"} for index in range(11)]
    cases = [
        ("unique-inventory", rows, None),
        ("duplicate-id", [*rows[:10], {"Website_ID": " 0 "}], "duplicate Website_ID"),
        ("missing-id", [{}], "missing or invalid Website_ID"),
    ]
    results = []
    with tempfile.TemporaryDirectory(prefix="n8n-traffic-inventory-") as folder:
        env = {
            **os.environ,
            "N8N_USER_FOLDER": folder,
            "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
            "N8N_TEMPLATES_ENABLED": "false",
            "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
        }
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        for case, case_rows, expected_error in cases:
            fixture = make_fixture(guard, case, case_rows)
            destination = Path(folder) / "workflow.json"
            destination.write_text(json.dumps([fixture]))
            run_n8n(exe, env, "import:workflow", f"--input={destination}")
            check_result(exe, env, case, case_rows, expected_error)
            results.append({"case": case, "outcome": "rejected" if expected_error else "accepted"})
    print(json.dumps({
        "n8n_version": version,
        "workflow_sha256": hashlib.sha256(body).hexdigest(),
        "scope": "Native n8n Code node, synthetic inventory only",
        "cases": results,
    }, indent=2))


if __name__ == "__main__":
    main()
