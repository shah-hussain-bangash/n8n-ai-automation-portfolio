"""Verify original import topology and exact editorial Code nodes with synthetic inputs.
Never execute the provider-facing source workflows or open a webhook listener.
"""
import copy, json, os, shutil, socket, tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke, read_result, assert_safe, round_trip_config
ROOT = Path(__file__).resolve().parents[1]
EDITORIAL = "examples/ai-editorial-topic-queue/workflow.json"
BACKUP = "examples/crm-backup-file-receiver/workflow.json"

def assert_source(w, path):
    assert w["active"] is False and not w.get("pinData")
    assert all(not n.get("credentials") and not n.get("disabled") for n in w["nodes"])
    nodes = {n["name"]: n for n in w["nodes"]}
    if path == EDITORIAL:
        expected = {"Schedule Trigger": "n8n-nodes-base.scheduleTrigger",
                    "Get row(s) in sheet": "n8n-nodes-base.googleSheets",
                    "Format Previous Topics": "n8n-nodes-base.code",
                    "Message a model": "@n8n/n8n-nodes-langchain.googleGemini",
                    "Parse Gemini Output": "n8n-nodes-base.code",
                    "Append row in sheet": "n8n-nodes-base.googleSheets"}
        for name in ("Get row(s) in sheet", "Append row in sheet"):
            p = nodes[name]["parameters"]
            assert p["documentId"]["value"] == "REPLACE_WITH_TEST_SPREADSHEET_ID"
            assert p["sheetName"]["value"] == "REPLACE_WITH_TEST_SHEET_NAME"
    else:
        expected = {"Authenticated backup receipt": "n8n-nodes-base.webhook",
                    "Upload backup file": "n8n-nodes-base.googleDrive"}
        p = nodes["Authenticated backup receipt"]["parameters"]
        assert (p["httpMethod"], p["authentication"], p["responseMode"]) == ("POST", "headerAuth", "onReceived")
        assert p["path"] == "example-crm-backup-upload"
        p = nodes["Upload backup file"]["parameters"]
        assert p["inputDataFieldName"] == "file"
        assert p["driveId"]["value"] == "REPLACE_WITH_TEST_DRIVE_ID"
        assert p["folderId"]["value"] == "REPLACE_WITH_TEST_FOLDER_ID"
    assert {n["name"]: n["type"] for n in w["nodes"]} == expected
    return nodes

def code_node(name, index, js):
    return {"name": name, "id": f"8de4a064-0a00-42c9-9fc1-{index:012d}",
            "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [index * 180, 100],
            "parameters": {"jsCode": js}}

def fixture_workflow(source, i, raw_text):
    core = {n["name"]: n for n in source["nodes"] if n["type"] == "n8n-nodes-base.code"}
    prior = [{"json": {"topic": " Fixture   prior "}}, {"json": {"topic": "fixture prior"}}]
    response = {"content": {"parts": [{"text": raw_text}]}}
    nodes = [{"name": "Manual Fixture Trigger", "id": "8de4a064-0a00-42c9-9fc1-000000009999",
              "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0,100], "parameters": {}}]
    nodes += [code_node("Seed fictional spreadsheet rows", 1, "return " + json.dumps(prior) + ";"),
              copy.deepcopy(core["Format Previous Topics"]),
              code_node("Seed fictional model response", 3, "return [{json:" + json.dumps(response) + "}];"),
              copy.deepcopy(core["Parse Gemini Output"])]
    connections = {left["name"]: {"main": [[{"node": right["name"], "type": "main", "index": 0}]]}
                   for left, right in zip(nodes, nodes[1:])}
    w = {"id": f"EditorialTest{i:03d}", "name": f"Editorial safe rehearsal {i}", "active": False,
         "nodes": nodes, "connections": connections, "settings": {"executionOrder": "v1"}, "pinData": {}}
    assert_safe(w)
    assert nodes[2] == core["Format Previous Topics"] and nodes[4] == core["Parse Gemini Output"]
    return w

def main():
    assert shutil.which("n8n")
    raw = {p: (ROOT / p).read_bytes() for p in (EDITORIAL, BACKUP)}
    source = {p: json.loads(b) for p, b in raw.items()}
    ideas = [{"pillar": "mechanics", "topic": f"Fixture topic {i}"} for i in range(8)]
    duplicate = [dict(ideas[0], topic="FIXTURE prior")] + ideas[1:]
    cases = [("valid_eight", json.dumps(ideas), None),
             ("fenced_eight", "```json\n" + json.dumps(ideas) + "\n```", None),
             ("duplicate_previous", json.dumps(duplicate), "Duplicate topic"),
             ("wrong_batch_size", json.dumps(ideas[:7]), "Expected eight topic objects")]
    reports = []
    with tempfile.TemporaryDirectory(prefix="n8n-provider-example-") as folder:
        workspace = Path(folder)
        with socket.socket() as broker:
            broker.bind(("127.0.0.1", 0))
            port = str(broker.getsockname()[1])
        env = {**os.environ, "DB_TYPE": "sqlite", "N8N_USER_FOLDER": folder,
               "N8N_DIAGNOSTICS_ENABLED": "false", "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
               "N8N_TEMPLATES_ENABLED": "false", "N8N_LOG_LEVEL": "info",
               "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": port,
               "NODE_FUNCTION_ALLOW_BUILTIN": "", "NODE_FUNCTION_ALLOW_EXTERNAL": "",
               "N8N_RUNNERS_INSECURE_MODE": "false", "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = invoke(env, "--version").stdout.strip().splitlines()[-1]
        assert version == "2.50.6"
        imports = workspace / "imports"
        imports.mkdir()
        for i, (path, w) in enumerate(source.items()):
            assert_source(w, path)
            (imports / f"source-{i}.json").write_text(json.dumps(w))
        fixtures = []
        for i, (label, payload, expected_error) in enumerate(cases):
            w = fixture_workflow(source[EDITORIAL], i, payload)
            fixtures.append(w)
            (imports / f"fixture-{i}.json").write_text(json.dumps(w))
        invoke(env, "import:workflow", "--separate", f"--input={imports}")
        exported = workspace / "roundtrip.json"
        invoke(env, "export:workflow", "--all", f"--output={exported}")
        actual = {w["name"]: w for w in json.loads(exported.read_text())}
        assert set(actual) == {w["name"] for w in source.values()} | {w["name"] for w in fixtures}
        for path, w in source.items():
            out = actual[w["name"]]
            assert_source(out, path)
            assert round_trip_config(w) == round_trip_config(out) and w["connections"] == out["connections"]
            reports.append({"case": "inactive_round_trip_import", "path": path, "status": "passed",
                            "sha256": sha256(raw[path]).hexdigest(), "inactive": True,
                            "connected_execution_performed": False})
        for (label, _, error), w in zip(cases, fixtures):
            out = actual[w["name"]]
            assert_safe(out)
            assert round_trip_config(w) == round_trip_config(out) and w["connections"] == out["connections"]
            cli = invoke(env, "execute", f"--id={out['id']}", "--rawOutput", allow_failure=True)
            result = read_result(cli.stdout)
            assert result is not None, label
            assert "Format Previous Topics" in result["runData"], label
            prior = result["runData"]["Format Previous Topics"][-1]["data"]["main"][0][0]["json"]
            assert prior["previousTopicsNormalized"] == ["fixture prior"], label
            if error:
                observed = result.get("error", {}).get("message", "")
                assert cli.returncode != 0 and error in observed and result.get("lastNodeExecuted") == "Parse Gemini Output", (label, observed)
                reports.append({"case": label, "status": "passed", "expected_rejection": error,
                                "terminal": "Parse Gemini Output", "previous_topics_normalized": True})
            else:
                assert cli.returncode == 0 and not result.get("error"), label
                assert result.get("lastNodeExecuted") == "Parse Gemini Output"
                assert set(result["runData"]) == {n["name"] for n in w["nodes"]}
                items = result["runData"]["Parse Gemini Output"][-1]["data"]["main"][0]
                rows = [x["json"] for x in items]
                assert len(rows) == 8 and len({r["id"] for r in rows}) == 8
                assert [r["topic"] for r in rows] == [x["topic"] for x in ideas]
                assert all(r["pillar"] == "mechanics" and r["status"] == "not_used" and r["source_notes"] == "" and r["date_used"] == "" for r in rows)
                reports.append({"case": label, "status": "passed", "row_count": len(rows),
                                "unique_ids": len({r["id"] for r in rows}), "all_unused": True,
                                "previous_topics_normalized": True, "terminal": "Parse Gemini Output"})
    print(json.dumps({"scope": "Isolated native n8n import and editorial Code-node rehearsal; no live provider calls or webhook executions",
                      "n8n_version": version, "cases": reports,
                      "backup_runtime_scope": "Inactive original import only; no listener, authentication request, file transfer or restore"},
                     indent=2))
if __name__ == "__main__":
    main()
