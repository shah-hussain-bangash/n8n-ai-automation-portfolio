"""Disposable native n8n rehearsal of the independent atomic storage planning candidate."""
import copy
import json
import os
import shutil
import socket
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke, read_result, assert_safe, round_trip_config

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/advisory-storage-contract/atomic-storage-candidate/workflow.json"
TERMINAL = "Validate storage plan"
SEED_PREFIX = "// Synthetic storage bundle only.\nreturn [{json:"
SEED_SUFFIX = "}];"

def field(report, key):
    for part in key.split("."):
        report = report[int(part)] if isinstance(report, list) else report[part]
    return report

def prepare(source):
    assert_safe(source)
    assert [n["type"] for n in source["nodes"]] == [
        "n8n-nodes-base.manualTrigger", "n8n-nodes-base.code", "n8n-nodes-base.code"]
    trigger, seed, terminal = source["nodes"]
    assert terminal["name"] == TERMINAL
    assert source["connections"] == {
        trigger["name"]: {"main": [[{"node": seed["name"], "type": "main", "index": 0}]]},
        seed["name"]: {"main": [[{"node": terminal["name"], "type": "main", "index": 0}]]}}
    code = seed["parameters"]["jsCode"]
    assert code.startswith(SEED_PREFIX) and code.endswith(SEED_SUFFIX)
    payload = json.loads(code[len(SEED_PREFIX):-len(SEED_SUFFIX)])
    # The original executes unchanged; only embedded fictional inputs vary.
    common = {"fixtureOnly": True, "writeEnabled": False, "providerRequests": 0, "policy": "fixture-storage-v1"}
    cases = [("baseline", source, {**common, "status": "validated_plan",
        "persistenceStatus": "not_attempted", "plannedCounts": {"websites":1,"seo_runs":1,"seo_issues":2,"keyword_opportunities":1,"pagespeed_results":1,"analytics_snapshots":1},
        "bundle.siteId": "fixture-site-a", "bundle.runId": "fixture-run-a",
        "bundle.analytics.clicks": 0, "bundle.analytics.sessions": None,
        "bundle.performance.0.score": None, "bundle.keywords.0.query": "fixture query, quoted 'value'",
        "bundle.issues.0.issueKey": "fixture-issue-a"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "StorageNative" + str(len(cases)).zfill(4)
        w["name"] = "Storage synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, {**common, **expected}))
    def invalid(name,change,reason):
        variant(name,change,{"status":"invalid_input","bundle":None,"reason":reason})
    variant("reordered",lambda f:f["issues"].reverse(),{"status":"validated_plan","bundle":payload,"persistenceStatus":"not_attempted"})
    variant("empty_children",lambda f:f.update(issues=[],keywords=[],performance=[]),{"status":"validated_plan","plannedCounts.seo_issues":0,"plannedCounts.keyword_opportunities":0,"plannedCounts.pagespeed_results":0,"persistenceStatus":"not_attempted"})
    variant("null_score",lambda f:f.update(overallScore=None),{"status":"validated_plan","bundle.overallScore":None})
    variant("zero_score",lambda f:f.update(overallScore=0),{"status":"validated_plan","bundle.overallScore":0})
    invalid("blank_run",lambda f:f.update(runId=" "),"identity or run contract")
    invalid("foreign_origin",lambda f:f.update(siteUrl="https://external.invalid/"),"identity or run contract")
    invalid("unknown_field",lambda f:f.update(raw="fixture-marker"),"identity or run contract")
    invalid("duplicate_issue",lambda f:f["issues"].append(f["issues"][0]),"issue identity or contract")
    invalid("duplicate_keyword",lambda f:f["keywords"].append(f["keywords"][0]),"keyword identity or contract")
    invalid("duplicate_performance",lambda f:f["performance"].append(f["performance"][0]),"performance identity or contract")
    invalid("impossible_analytics",lambda f:f["analytics"].update(clicks=51),"analytics contract")
    invalid("oversized_batch",lambda f:f.update(issues=[f["issues"][0]]*101),"bounded batch")
    return cases

def main():
    raw = (ROOT / SOURCE).read_bytes()
    source = json.loads(raw)
    cases = prepare(source)
    fingerprint = sha256(raw).hexdigest()
    if sys.argv[1:] == ["--preflight"]:
        print(json.dumps({"status": "preflight_only", "workflow_sha256": fingerprint,
                          "prepared_execution_cases": [c[0] for c in cases]}))
        return
    assert not sys.argv[1:]
    assert shutil.which("n8n"), "n8n executable required"
    rows = []
    with tempfile.TemporaryDirectory(prefix="n8n-storage-seo-") as folder:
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
        assert version == "2.50.6", version
        imports = workspace / "imports"
        imports.mkdir()
        for i, (_, wf, _) in enumerate(cases):
            (imports / f"fixture-{i}.json").write_text(json.dumps(wf), encoding="utf-8")
        invoke(env, "import:workflow", "--separate", f"--input={imports}")
        exported = workspace / "roundtrip.json"
        invoke(env, "export:workflow", "--all", f"--output={exported}")
        actual = {w["name"]: w for w in json.loads(exported.read_text())}
        assert set(actual) == {w["name"] for _, w, _ in cases}
        for name, wf, expected in cases:
            out = actual[wf["name"]]
            assert_safe(out)
            assert round_trip_config(wf) == round_trip_config(out)
            assert wf["connections"] == out["connections"]
            if name == "baseline":
                rows.append({"case": "inactive_original_round_trip", "status": "passed",
                             "workflow_sha256": fingerprint, "inactive": True})
            cli = invoke(env, "execute", f"--id={out['id']}", "--rawOutput", allow_failure=True)
            result = read_result(cli.stdout)
            if cli.returncode or result is None or result.get("error"):
                raise RuntimeError(f"{name}: no successful native terminal result")
            assert result.get("lastNodeExecuted") == TERMINAL
            assert set(result["runData"]) == {n["name"] for n in wf["nodes"]}
            report = result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            assert 'fixture-marker' not in json.dumps(report)
            assert report['writeEnabled'] is False
            if report['status'] == 'validated_plan':
                assert report['persistenceStatus'] == 'not_attempted'
            else:
                assert report['bundle'] is None
            observed = {}
            for key, value in expected.items():
                actual_value = field(report, key)
                assert actual_value == value, (name, key, actual_value, value)
                observed[key] = actual_value
            rows.append({"case": name, "status": "passed", "assertions": observed,
                         "terminal_node": TERMINAL, "round_trip_inactive": True})
    print(json.dumps({"scope": "Native isolated n8n synthetic atomic storage planning rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
