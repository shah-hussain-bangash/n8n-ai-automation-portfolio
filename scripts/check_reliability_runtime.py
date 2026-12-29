"""Native n8n rehearsal of inactive reliability examples; no external integrations."""
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MON = "examples/monitoring-completion-gate/workflow.json"
DRIVE = "examples/drive-quota-guard/workflow.json"
SOURCES = (MON, DRIVE)

def invoke(env, *args, allow_failure=False):
    result = subprocess.run(["n8n", *args], env=env, text=True, capture_output=True, timeout=120)
    if result.returncode and not allow_failure:
        raise RuntimeError(result.stderr[-1600:] or result.stdout[-1600:])
    return result

def read_result(text):
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == "{"), None)
    if start is None:
        return None
    output, _ = json.JSONDecoder().raw_decode("\n".join(lines[start:]).lstrip())
    return output["data"]["resultData"]

def assert_safe(workflow):
    assert workflow["active"] is False
    assert not workflow.get("pinData")
    assert all(n["type"] in ("n8n-nodes-base.manualTrigger", "n8n-nodes-base.code")
               and not n.get("credentials") and not n.get("disabled") for n in workflow["nodes"])

def round_trip_config(workflow):
    return {n["name"]: (n["type"], n["typeVersion"], n["parameters"]) for n in workflow["nodes"]}

def fixture_for_drive(source, state):
    w = copy.deepcopy(source)
    w["name"] = "Drive fixture " + state
    payload = {"fixtureOnly": True, "allowedFolders": ["fixture-folder-a"],
               "events": [{"eventId": "fixture-event-a", "fileId": "fixture-file-a",
                           "folderId": "fixture-folder-a", "type": "file_created"}],
               "providerState": state}
    seed = "Seed Drive Fixture"
    w["nodes"].insert(1, {"name": seed, "id": "8de4a064-0a00-42c9-9fc1-000000000011",
                         "type": "n8n-nodes-base.code", "typeVersion": 2,
                         "position": [120, 200], "parameters": {"jsCode": "return [{json:" + json.dumps(payload) + "}];"}})
    w["connections"]["Manual Trigger"]["main"][0][0]["node"] = seed
    w["connections"][seed] = {"main": [[{"node": "Review File Metadata Fixtures", "type": "main", "index": 0}]]}
    return w

def main():
    if not shutil.which("n8n"):
        raise RuntimeError("n8n executable required")
    raw = {p: (ROOT / p).read_bytes() for p in SOURCES}
    originals = {p: json.loads(raw[p]) for p in SOURCES}
    rows = []
    with tempfile.TemporaryDirectory(prefix="n8n-reliability-") as folder:
        workspace = Path(folder)
        with socket.socket() as broker:
            broker.bind(("127.0.0.1", 0))
            port = str(broker.getsockname()[1])
        env = {**os.environ, "DB_TYPE": "sqlite", "N8N_USER_FOLDER": folder,
               "N8N_DIAGNOSTICS_ENABLED": "false", "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
               "N8N_TEMPLATES_ENABLED": "false", "N8N_LOG_LEVEL": "info",
               "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": port,
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = invoke(env, "--version").stdout.strip().splitlines()[-1]
        assert version == "2.50.6", version
        imports = workspace / "imports"
        imports.mkdir()
        for i, source in enumerate(originals.values()):
            assert_safe(source)
            (imports / f"source-{i}.json").write_text(json.dumps(source), encoding="utf-8")
        invoke(env, "import:workflow", "--separate", f"--input={imports}")
        exported = workspace / "roundtrip.json"
        invoke(env, "export:workflow", "--all", f"--output={exported}")
        actual = {w["name"]: w for w in json.loads(exported.read_text())}
        assert set(actual) == {w["name"] for w in originals.values()}
        for path, source in originals.items():
            out = actual[source["name"]]
            assert_safe(out)
            assert round_trip_config(source) == round_trip_config(out)
            assert source["connections"] == out["connections"]
            rows.append({"case": "round_trip_import", "path": path, "status": "passed",
                         "sha256": sha256(raw[path]).hexdigest(), "inactive": True})

        def execute(workflow, terminal):
            result = read_result(invoke(env, "execute", f"--id={workflow['id']}", "--rawOutput").stdout)
            assert result is not None and not result.get("error")
            assert result.get("lastNodeExecuted") == terminal
            assert set(result["runData"]) == {n["name"] for n in workflow["nodes"]}
            return result["runData"][terminal][-1]["data"]["main"][0][0]["json"]

        monitor = actual[originals[MON]["name"]]
        report = execute(monitor, "Require Completion")
        assert report["rehearsalStatus"] == "complete" and report["checked"] == 2
        assert report["up"] == 1 and report["down"] == 1
        assert report["productionValidated"] is False and report["externalRequests"] == 0
        rows.append({"case": "monitoring_complete_seeded", "status": "passed", "report": report})

        drive = actual[originals[DRIVE]["name"]]
        rejected = execute(drive, "Review File Metadata Fixtures")
        assert rejected["status"] == "rejected" and rejected["reason"] == "invalid_fixture"
        assert rejected["transferEnabled"] is False and rejected["writeEnabled"] is False
        rows.append({"case": "drive_bare_trigger_rejected", "status": "passed", "report": rejected})

        for state, reason in [("available", "held_for_review"), ("quota_exceeded", "defer_quota")]:
            fixture = fixture_for_drive(originals[DRIVE], state)
            fixture["id"] = "ReliabilityDrive" + ("Ready" if state == "available" else "Quota")
            assert_safe(fixture)
            assert fixture["nodes"][-1]["parameters"] == originals[DRIVE]["nodes"][-1]["parameters"]
            file = workspace / "fixture.json"
            file.write_text(json.dumps([fixture]), encoding="utf-8")
            invoke(env, "import:workflow", f"--input={file}")
            report = execute(fixture, "Review File Metadata Fixtures")
            assert report["status"] == "review_only" and report["providerState"] == state
            assert len(report["decisions"]) == 1 and report["decisions"][0]["reason"] == reason
            assert report["transferEnabled"] is False and report["writeEnabled"] is False
            assert report["automaticRetries"] == 0 and report["requiresHumanReview"] is True
            rows.append({"case": "drive_" + state, "status": "passed", "report": report})
    print(json.dumps({"scope": "Native isolated n8n round-trip imports and synthetic execution; no production validation",
                      "n8n_version": version, "cases": rows}, indent=2))

if __name__ == "__main__":
    main()
