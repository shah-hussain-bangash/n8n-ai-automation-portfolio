"""Disposable native n8n rehearsal of the independent raw-report candidate."""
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
SOURCE = "examples/analytics-audit-comparison/raw-report-candidate/workflow.json"
TERMINAL = "Validate and compare reported scopes"
SEED_PREFIX = "// Fictional provider-shaped reports only.\nreturn [{json:"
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
    cases = [("baseline", source, {
        "status": "fixture_report",
        "windows.current.start": "2026-11-30",
        "windows.previous.end": "2026-11-29",
        "results.ga4Property.current.totals.sessions": 100,
        "results.ga4Property.previous.totals.totalUsers": 70,
        "results.ga4Property.current.totals.engagementRate": 0.6,
        "results.ga4Organic.current.totals.sessions": 40,
        "results.ga4Landing.current.truncated": True,
        "results.gscProperty.current.totals.clicks": 70,
        "results.gscQueryPage.comparison.status": "observed_pairs_only",
        "results.gscQueryPage.comparison.matched.0.positionDelta": -3,
        "results.gscQueryPage.comparison.unobservedCurrent.0.0": "old sample"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture["reports"])
        w = copy.deepcopy(source)
        w["id"] = "RawSEONative" + str(len(cases)).zfill(4)
        w["name"] = "Raw SEO synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, expected))
    variant("previous_http_failure", lambda r: r["gscProperty"]["previous"].update(httpStatus=503), {
        "results.gscProperty.previous.status": "unavailable",
        "results.gscProperty.comparison.status": "not_comparable"})
    variant("landing_http_failure", lambda r: r["ga4Landing"]["current"].update(httpStatus=401), {
        "results.ga4Landing.current.status": "unavailable",
        "results.ga4Property.current.totals.sessions": 100})
    variant("zero_baseline", lambda r: [v.update(value="0") for v in
            r["ga4Property"]["previous"]["body"]["rows"][0]["metricValues"]], {
        "results.ga4Property.previous.status": "ok",
        "results.ga4Property.previous.totals.sessions": 0,
        "results.ga4Property.comparison.metrics.sessions.relativeChange": None})
    variant("thresholded", lambda r: r["ga4Property"]["current"]["body"]["metadata"].update(subjectToThresholding=True), {
        "results.ga4Property.current.status": "incomplete",
        "results.ga4Property.comparison.status": "not_comparable"})
    variant("period_mismatch", lambda r: r["ga4Organic"]["current"]["manifest"].update(period="previous"), {
        "results.ga4Organic.current.status": "invalid",
        "results.ga4Organic.comparison.status": "not_comparable"})
    variant("empty_report", lambda r: r["gscProperty"]["current"]["body"].update(rows=[]), {
        "results.gscProperty.current.status": "no_report_rows",
        "results.gscProperty.comparison.status": "not_comparable"})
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
    with tempfile.TemporaryDirectory(prefix="n8n-raw-seo-") as folder:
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
    print(json.dumps({"scope": "Native isolated n8n synthetic raw-report rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
