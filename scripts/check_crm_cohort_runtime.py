"""Disposable native n8n rehearsal of the independent CRM cohort reconciliation candidate."""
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
SOURCE = "examples/crm-activity-reporting/cohort-reconciliation-candidate/workflow.json"
TERMINAL = "Reconcile team activity cohort"
SEED_PREFIX = "// Synthetic CRM cohort only.\nreturn [{json:"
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
    # Exact terminal adapter; changes confined to synthetic seed copies.
    common = {"fixtureOnly":True,"reviewOnly":True,"writeEnabled":False,"sendEnabled":False,
        "providerRequests":0,"employmentDecisionEnabled":False,"policy":"fixture-crm-cohort-v1"}
    cases=[("baseline",source,{**common,"status":"incomplete_coverage",
        "report.coverage":{"complete":9,"partial":1,"unavailable":0,"missing":0,"mismatch":0},
        "report.metrics.calls.reportedTotal":3,"report.metrics.calls.reportedCompleted":2,
        "report.metrics.calls.completeCohortRate":None,"report.metrics.leads.reportedTotal":0,
        "report.windowStartUtc":"2026-12-20T20:00:00.000Z","report.windowEndExclusiveUtc":"2026-12-27T20:00:00.000Z",
        "report.expectedCells":10,"report.uniqueActivityCount":3,"report.persistenceStatus":"not_attempted"})]
    def variant(name,change,expected):
        fixture=copy.deepcopy(payload)
        change(fixture)
        w=copy.deepcopy(source)
        w["id"]="CohortNative"+str(len(cases)).zfill(4)
        w["name"]="CRM cohort synthetic "+name
        w["nodes"][1]["parameters"]["jsCode"]=SEED_PREFIX+json.dumps(fixture)+SEED_SUFFIX
        assert w["nodes"][2]==terminal
        assert_safe(w)
        cases.append((name,w,{**common,**expected}))
    def cell(f,a,k):
        return next(r for r in f["coverage"] if r["agentId"]==a and r["kind"]==k)
    def invalid(name,change,reason):
        variant(name,change,{"status":"invalid_input","report":None,"reason":reason})
    variant("complete_weighted",lambda f:cell(f,"fixture-agent-b","calls").update(state="complete",expectedCount=1),
        {"status":"complete_coverage","report.metrics.calls.completeCohortRate":0.6667,"report.coverage.complete":10})
    variant("count_mismatch",lambda f:cell(f,"fixture-agent-a","calls").update(expectedCount=3),
        {"status":"incomplete_coverage","report.coverage.mismatch":1,"report.metrics.calls.reportedTotal":1,"report.metrics.calls.completeCohortRate":None})
    variant("missing_metric",lambda f:f.update(coverage=[r for r in f["coverage"] if r["kind"]!="leads"]),
        {"status":"incomplete_coverage","report.metrics.leads.reportedTotal":None,"report.metrics.leads.coverage.missing":2})
    variant("duplicate_replay",lambda f:f["activities"].append(f["activities"][0]),
        {"report.uniqueActivityCount":3,"report.duplicateReplayCount":1,"report.metrics.calls.reportedTotal":3})
    variant("post_window_completion",lambda f:f["activities"][1].update(completedAt="2026-12-27T20:00:00Z"),
        {"report.metrics.calls.reportedCompleted":2})
    variant("roster_order",lambda f:f["expectedAgentIds"].reverse(),
        {"report.reportKey":json.dumps(["weekly","2026-12-21","2026-12-27","Asia/Dubai",["fixture-agent-a","fixture-agent-b"]],separators=(",",":"))})
    def leap_month(f):
        f.update(period={"type":"monthly","start":"2028-02-01","end":"2028-02-29","timezone":"Asia/Dubai"},
            asOf="2028-03-01T00:00:00Z",activities=[])
        for r in f["coverage"]:r.update(state="complete",expectedCount=0)
    variant("leap_month",leap_month,{"status":"complete_coverage","report.windowEndExclusiveUtc":"2028-02-29T20:00:00.000Z",
        "report.metrics.calls.reportedTotal":0,"report.metrics.calls.completeCohortRate":None})
    invalid("not_closed",lambda f:f.update(asOf="2026-12-27T19:59:59Z"),"period not closed")
    invalid("boundary_excluded",lambda f:f["activities"][1].update(occurredAt="2026-12-27T20:00:00Z"),"activity contract")
    invalid("duplicate_coverage",lambda f:f["coverage"].append(f["coverage"][0]),"duplicate coverage")
    invalid("conflicting_ownership",lambda f:f["activities"].append({**f["activities"][0],"agentId":"fixture-agent-b"}),"conflicting activity replay")
    invalid("unexpected_field",lambda f:f["activities"][0].update(name="fixture-private-marker"),"activity contract")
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
    with tempfile.TemporaryDirectory(prefix="n8n-crm-cohort-") as folder:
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
            assert 'fixture-private-marker' not in json.dumps(report)
            assert 'fixture-act-a' not in json.dumps(report)
            assert report['sendEnabled'] is False and report['writeEnabled'] is False
            assert report['employmentDecisionEnabled'] is False
            if report['status'] != 'invalid_input':
                assert report['report']['persistenceStatus'] == 'not_attempted'
                assert report['report']['scope'] == 'team_activity_only'
            else:
                assert report['report'] is None
            observed = {}
            for key, value in expected.items():
                actual_value = field(report, key)
                assert actual_value == value, (name, key, actual_value, value)
                observed[key] = actual_value
            rows.append({"case": name, "status": "passed", "assertions": observed,
                         "terminal_node": TERMINAL, "round_trip_inactive": True})
    print(json.dumps({"scope": "Native isolated n8n synthetic CRM cohort reconciliation rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
