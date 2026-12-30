"""Disposable native n8n rehearsal of the independent coverage-aware reporting candidate."""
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
SOURCE = "examples/seo-reporting-error-fixtures/coverage-reporting-candidate/workflow.json"
TERMINAL = "Reconcile reporting and error evidence"
SEED_PREFIX = "// Synthetic report and errors only.\nreturn [{json:"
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
    # Original and synthetic seed variants preserve the exact terminal adapter.
    common = {"fixtureOnly":True,"reviewOnly":True,"sendEnabled":False,"writeEnabled":False,"providerRequests":0,"policy":"fixture-report-v1"}
    cases = [("baseline",source,{**common,"status":"incomplete_coverage","report.healthStatus":"critical_review",
        "report.counters":{"complete":1,"partial":0,"failed":1,"unavailable":0,"missing":1},
        "report.portfolioScore":None,"report.reportedScoreMean":72,"report.scoreCoverage":1,
        "report.observedResolvedIssues":1,"report.errorEventCount":2,"errors.0.occurrences":2,
        "errors.0.firstSeen":"2026-12-30T06:00:00Z","errors.0.lastSeen":"2026-12-30T06:03:00Z",
        "errors.0.maxRetryCount":2,"alerts.0.severity":"P0","draftStatus":"test_suppressed",
        "notificationDelivery":"not_attempted","logPersistence":"not_attempted","automaticRetries":0})]
    def variant(name, change, expected):
        fixture=copy.deepcopy(payload)
        change(fixture)
        w=copy.deepcopy(source)
        w["id"]="ReportNative"+str(len(cases)).zfill(4)
        w["name"]="Reporting synthetic "+name
        w["nodes"][1]["parameters"]["jsCode"]=SEED_PREFIX+json.dumps(fixture)+SEED_SUFFIX
        assert w["nodes"][2]==terminal
        assert_safe(w)
        cases.append((name,w,{**common,**expected}))
    def invalid(name,change,reason):
        variant(name,change,{"status":"invalid_input","report":None,"alerts":[],"errors":[],"reason":reason})
    variant("alert_test",lambda f:f.update(mode="alert"),{"draftStatus":"test_suppressed","status":"incomplete_coverage"})
    variant("portfolio_test",lambda f:f.update(mode="portfolio"),{"draftStatus":"test_suppressed","status":"incomplete_coverage"})
    variant("review_only",lambda f:f.update(testMode=False),{"draftStatus":"review_required","notificationDelivery":"not_attempted"})
    variant("existing_critical",lambda f:f["sites"][0]["issues"][0].update(lifecycle="existing"),{"criticalReview.0.findingId":"fixture-issue-a","report.healthStatus":"critical_review","alerts.0.severity":"P1"})
    variant("resolved_anomaly",lambda f:f["sites"][0]["anomalies"][0].update(lifecycle="resolved_explicit_recheck"),{"alerts.0.findingId":"fixture-issue-a","alerts.1.type":"error"})
    variant("identical_replay",lambda f:f["errors"].append({**f["errors"][0],"rawMessage":"fixture-secret-marker-2"}),{"report.duplicateReplayCount":1,"report.errorEventCount":2,"errors.0.occurrences":2})
    variant("distinct_http_status",lambda f:f["errors"][1].update(httpStatus=504),{"report.errorGroupCount":2,"report.errorEventCount":2,"errors.0.occurrences":1,"errors.1.occurrences":1})
    def complete_critical(f):
        f.update(expectedSiteIds=["fixture-site-a"],sites=f["sites"][:1],errors=[])
    variant("complete_critical",complete_critical,{"status":"complete_coverage","report.portfolioScore":None,"report.healthStatus":"critical_review"})
    def complete_zero(f):
        complete_critical(f)
        f["sites"][0].update(score=0,issues=[],anomalies=[])
    variant("complete_zero",complete_zero,{"status":"complete_coverage","report.portfolioScore":0,"report.healthStatus":"no_reported_alerts"})
    variant("all_failed",lambda f:f.update(expectedSiteIds=["fixture-site-b"],sites=f["sites"][1:]),{"status":"all_failed","report.healthStatus":"failure_review","report.portfolioScore":None})
    invalid("conflicting_event",lambda f:f["errors"].append({**f["errors"][0],"retryCount":3}),"conflicting event replay")
    invalid("duplicate_site",lambda f:f["sites"].append(f["sites"][0]),"site outcome contract")
    invalid("malformed_http",lambda f:f["errors"][0].update(httpStatus="503oops"),"error contract")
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
    with tempfile.TemporaryDirectory(prefix="n8n-reporting-seo-") as folder:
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
            assert 'fixture-secret-marker' not in json.dumps(report)
            assert report['sendEnabled'] is False and report['writeEnabled'] is False
            if report['status'] != 'invalid_input':
                assert report['notificationDelivery'] == 'not_attempted'
                assert report['logPersistence'] == 'not_attempted'
                assert report['automaticRetries'] == 0
            else:
                assert report['report'] is None
            observed = {}
            for key, value in expected.items():
                actual_value = field(report, key)
                assert actual_value == value, (name, key, actual_value, value)
                observed[key] = actual_value
            rows.append({"case": name, "status": "passed", "assertions": observed,
                         "terminal_node": TERMINAL, "round_trip_inactive": True})
    print(json.dumps({"scope": "Native isolated n8n synthetic coverage-aware reporting rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
