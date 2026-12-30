"""Disposable native n8n rehearsal of the independent scoring and lifecycle candidate."""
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
SOURCE = "examples/seo-scoring-lifecycle/evidence-lifecycle-candidate/workflow.json"
TERMINAL = "Reconcile score and issue lifecycle"
SEED_PREFIX = "// Synthetic audit plans, outcomes and history only.\nreturn [{json:"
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
        "status": "fixture_review", "reviewOnly": True,
        "score.status": "complete_fixture", "score.overall": 93.5,
        "score.scoreDelta": 0.5, "score.equivalentScope": True,
        "current.representedWeight": 100, "current.categories.technical.observedPenalty": 20,
        "severityCounts.P1": 1, "lifecycle.0.state": "worsened",
        "lifecycle.1.state": "reopened",
        "lifecycle.1.suppliedHistory.resolvedAt": "2026-12-20",
        "lifecycle.2.state": "newly_observed",
        "lifecycle.3.state": "resolved_explicit_recheck",
        "lifecycle.3.recheckEvidenceId": "fixture-current-1",
        "metrics.anomalies.0.status": "decline_review",
        "metrics.anomalies.1.status": "decline_review"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "ScoreNative" + str(len(cases)).zfill(5)
        w["name"] = "Score SEO synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, expected))
    def sole_category(f):
        for name in ("plan", "results"):
            f["current"][name] = [r for r in f["current"][name] if r["category"]=="conversion"]
    variant("sole_category", sole_category, {
        "score.status": "incomplete", "score.overall": None,
        "current.representedWeight": 5, "current.categories.conversion.score": 100})
    variant("missing_recheck", lambda f: f["current"]["results"].pop(1), {
        "score.overall": None, "lifecycle.3.state": "not_rechecked",
        "current.categories.technical.checked": 1})
    def changed_scope(f):
        f["current"]["plan"].pop(1)
        f["current"]["results"].pop(1)
    variant("changed_scope", changed_scope, {
        "score.equivalentScope": False, "score.scoreDelta": None,
        "lifecycle.3.state": "not_rechecked"})
    variant("duplicate_result", lambda f: f["current"]["results"].append(f["current"]["results"][0]), {
        "score.overall": None, "current.invalidResponses": 1,
        "current.categories.technical.observedPenalty": 0})
    variant("critical_current", lambda f: f["current"]["results"][0].update(severity="P0"), {
        "score.status": "critical_review", "score.overall": None,
        "score.currentP0": 1, "current.representedWeight": 100})
    def critical_missing(f):
        f["previous"]["results"][1]["severity"] = "P0"
        f["current"]["results"].pop(1)
    variant("critical_prior_pending", critical_missing, {
        "score.status": "critical_review", "score.pendingP0": 1,
        "score.overall": None, "lifecycle.3.state": "not_rechecked"})
    variant("critical_prior_resolved", lambda f: f["previous"]["results"][1].update(severity="P0"), {
        "score.pendingP0": 0, "score.status": "complete_fixture",
        "score.scoreDelta": None, "lifecycle.3.state": "resolved_explicit_recheck"})
    variant("same_run", lambda f: f["previous"].update(runId=f["current"]["runId"]), {
        "score.equivalentScope": False, "score.scoreDelta": None,
        "lifecycle.3.state": "not_rechecked"})
    variant("invalid_history", lambda f: f["history"][0].update(resolvedAt="2026-12-31"), {
        "historyStatus": "invalid", "lifecycle.1.state": "newly_observed"})
    variant("zero_baseline", lambda f: f["metrics"]["previous"].update(clicks=0,impressions=0), {
        "metrics.comparison": "comparable", "metrics.anomalies.0.status":"zero_baseline",
        "metrics.anomalies.0.relativeChange": None, "metrics.anomalies.1.status": "zero_baseline"})
    variant("missing_baseline", lambda f: f["metrics"].pop("previous"), {
        "metrics.previous.status": "not_supplied", "metrics.comparison": "not_comparable",
        "metrics.anomalies": []})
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
    with tempfile.TemporaryDirectory(prefix="n8n-scoring-seo-") as folder:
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
    print(json.dumps({"scope": "Native isolated n8n synthetic scoring lifecycle rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
