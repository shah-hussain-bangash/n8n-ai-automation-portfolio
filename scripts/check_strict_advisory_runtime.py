"""Disposable native n8n rehearsal of the independent strict advisory candidate."""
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
SOURCE = "examples/advisory-storage-contract/strict-advisory-candidate/workflow.json"
TERMINAL = "Validate advisory evidence and response"
SEED_PREFIX = "// Synthetic advisory findings and model response only.\nreturn [{json:"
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
    # Only seed input varies. Original adapter and topology remain byte-identical.
    common = {"reviewOnly": True, "execute": False, "publish": False, "providerRequests": 0}
    cases = [("baseline", source, {**common, "status": "review_ready",
        "findingCount": 4, "promptFindingCount": 4, "recommendations.0.findingId": "fixture-f2",
        "recommendations.0.verified": False, "recommendations.0.reviewRequired": True,
        "recommendations.0.execute": False, "recommendations.0.publish": False,
        "recommendations.1.priority": "P1", "criticalReview.0.findingId": "fixture-f2",
        "missingCriticalIds": [], "omittedPromptFindingIds": []})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "AdvNative" + str(len(cases)).zfill(7)
        w["name"] = "Advisory synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, {**common, **expected}))
    def parsed(f, change):
        cell = f["model"]["body"]["output"][0]["content"][0]
        response = json.loads(cell["text"])
        change(response)
        cell["text"] = json.dumps(response)
    variant("disabled", lambda f: f.update(enabled=False), {"status":"disabled","prompt":None,"recommendations":[]})
    variant("no_response", lambda f: f.pop("model"), {"status":"response_not_supplied","criticalReview.0.findingId":"fixture-f2","recommendations":[]})
    variant("unavailable", lambda f: f.update(model={"status":"unavailable","error":"fixture-error-marker"}), {"status":"model_unavailable","recommendations":[]})
    variant("omitted_critical", lambda f: parsed(f, lambda r: r.update(recommendations=[v for v in r["recommendations"] if v["priority"]!="P0"])), {"status":"valid_partial_review","missingCriticalIds":["fixture-f2"],"criticalReview.0.findingId":"fixture-f2","recommendations.0.priority":"P1"})
    variant("empty_recommendations", lambda f: parsed(f, lambda r: r.update(recommendations=[])), {"status":"no_recommendations","recommendations":[],"missingCriticalIds":["fixture-f2"]})
    variant("wrong_evidence", lambda f: parsed(f, lambda r: r["recommendations"][0].update(evidenceId="fixture-other")), {"status":"invalid_response","recommendations":[],"reason":"evidence or enum validation"})
    variant("wrong_action", lambda f: parsed(f, lambda r: r["recommendations"][0].update(action="publish")), {"status":"invalid_response","recommendations":[],"reason":"evidence or enum validation"})
    variant("wrong_request", lambda f: f["model"].update(requestRef="fixture-other"), {"status":"invalid_response","recommendations":[],"reason":"request correlation"})
    variant("free_text", lambda f: parsed(f, lambda r: r["recommendations"][0].update(text="fixture-unsupported")), {"status":"invalid_response","recommendations":[],"reason":"recommendation identity or schema"})
    variant("malformed", lambda f: f["model"]["body"]["output"][0]["content"][0].update(text="{"), {"status":"invalid_response","recommendations":[],"reason":"malformed JSON"})
    variant("duplicate_identity", lambda f: f["findings"].append(f["findings"][0]), {"status":"invalid_input","recommendations":[],"reason":"duplicate finding identity"})
    def many(f):
        f["findings"] = [{**f["findings"][0], "findingId":f"fixture-batch-{i}", "evidenceId":f"fixture-e-{i}", "url":f"https://advice-fixture.invalid/batch-{i}", "severity":"P0" if i==20 else "P2"} for i in range(21)]
        f.pop("model")
    variant("bounded_selection", many, {"status":"response_not_supplied","promptFindingCount":20,"omittedFindingCount":1,"criticalReview.0.findingId":"fixture-batch-20","prompt.data.findings.0.severity":"P0"})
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
    with tempfile.TemporaryDirectory(prefix="n8n-advisory-seo-") as folder:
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
            assert 'fixture-untrusted-marker' not in json.dumps(report)
            assert 'fixture-error-marker' not in json.dumps(report)
            observed = {}
            for key, value in expected.items():
                actual_value = field(report, key)
                assert actual_value == value, (name, key, actual_value, value)
                observed[key] = actual_value
            rows.append({"case": name, "status": "passed", "assertions": observed,
                         "terminal_node": TERMINAL, "round_trip_inactive": True})
    print(json.dumps({"scope": "Native isolated n8n synthetic strict advisory rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
