"""Disposable native n8n rehearsal of the independent raw performance candidate."""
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
SOURCE = "examples/pagespeed-cwv-fixtures/raw-performance-candidate/workflow.json"
TERMINAL = "Reconcile URL-device performance coverage"
SEED_PREFIX = "// Synthetic PageSpeed-shaped evidence only.\nreturn [{json:"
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
    # Original executes unchanged; each copy varies only the embedded synthetic input.
    origin = payload["config"]["origin"]
    cases = [("baseline", source, {
        "status": "partial", "reviewOnly": True,
        "counts.expectedPairs": 4, "counts.duplicateUrls": 1,
        "counts.labComplete": 3, "counts.pageFieldComplete": 2,
        "counts.completePairs": 2, "counts.partialPairs": 1,
        "counts.unavailablePairs": 1, "counts.pagePasses": 1,
        "results.0.device": "mobile", "results.0.pageAssessment": "poor",
        "results.0.originField.assessment": "pass",
        "results.0.lab.metrics.performanceScore": 35,
        "results.1.device": "desktop", "results.1.pageAssessment": "pass",
        "results.1.pageField.metrics.inpMs.value": 0,
        "results.1.pageField.metrics.cls.value": 0.1,
        "results.2.pageAssessment": "unknown",
        "results.2.originField.assessment": "pass",
        "results.3.status": "not_observed"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "PerfNative" + str(len(cases)).zfill(6)
        w["name"] = "Performance SEO synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, expected))
    variant("all_http_unavailable", lambda f: [r.update(httpStatus=503) for r in f["responses"]], {
        "status": "unavailable", "counts.completePairs": 0,
        "counts.unavailablePairs": 4, "results.0.status": "http_unavailable"})
    variant("empty_body", lambda f: f["responses"][0].update(body={}), {
        "results.0.status": "measurements_unavailable",
        "results.0.pageAssessment": "unknown", "counts.completePairs": 1})
    variant("missing_inp", lambda f: f["responses"][0]["body"]["loadingExperience"]["metrics"].pop("INTERACTION_TO_NEXT_PAINT"), {
        "results.0.pageField.status": "partial", "results.0.pageAssessment": "unknown",
        "results.0.lab.status":"complete", "results.0.pageField.missing":["inpMs"]})
    variant("wrong_field_scope", lambda f: f["responses"][0]["body"]["loadingExperience"].update(id=origin), {
        "results.0.pageField.status": "scope_mismatch",
        "results.0.pageAssessment": "unknown", "results.0.originField.assessment": "pass"})
    variant("wrong_device", lambda f: f["responses"][0].update(device="desktop"), {
        "results.0.status": "invalid_response_identity", "counts.rejectedResponses": 1,
        "results.0.pageAssessment": "unknown"})
    variant("duplicate_response", lambda f: f["responses"].append(f["responses"][0]), {
        "results.0.status": "invalid_response_identity", "counts.rejectedResponses": 1})
    variant("runtime_error", lambda f: f["responses"][0]["body"]["lighthouseResult"].update(runtimeError={"code":"ERRORED"}), {
        "results.0.lab.status": "runtime_error", "results.0.pageAssessment": "poor",
        "results.0.status": "partial"})
    variant("invalid_cls_scale", lambda f: f["responses"][0]["manifest"].update(fieldClsScale=1), {
        "results.0.pageField.status": "invalid_manifest", "results.0.pageAssessment": "unknown"})
    def complete(f):
        f["urls"] = [origin + "/a"]
        f["responses"] = f["responses"][:2]
    variant("complete_not_all_pass", complete, {
        "status": "complete_selected_fixture", "counts.completePairs": 2,
        "counts.pagePasses": 1, "results.0.pageAssessment": "poor"})
    variant("invalid_cap", lambda f: f["config"].update(limit=-1), {
        "status": "invalid_input", "requests": [], "reviewOnly": True})
    def empty_targets(f):
        f["urls"] = []
        f["responses"] = []
    variant("no_targets", empty_targets, {"status": "no_targets", "requests": [], "counts.expectedPairs": 0})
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
    with tempfile.TemporaryDirectory(prefix="n8n-performance-seo-") as folder:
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
            observed = {}
            for key, value in expected.items():
                actual_value = field(report, key)
                assert actual_value == value, (name, key, actual_value, value)
                observed[key] = actual_value
            rows.append({"case": name, "status": "passed", "assertions": observed,
                         "terminal_node": TERMINAL, "round_trip_inactive": True})
    print(json.dumps({"scope": "Native isolated n8n synthetic raw performance rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
