"""Disposable native n8n rehearsal of the independent crawl coverage candidate."""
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
SOURCE = "examples/technical-seo-fixtures/crawl-coverage-candidate/workflow.json"
TERMINAL = "Reconcile crawl and link coverage"
SEED_PREFIX = "// Synthetic normalized crawl observations only.\nreturn [{json:"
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
        "status": "fixture_report",
        "counts.discovered": 4,
        "counts.planned": 4,
        "counts.htmlParsed": 3,
        "counts.eligibleCandidates": 2,
        "sitemap.duplicates": 1,
        "pages.1.indexEligibility": "eligible_candidate_only",
        "pages.2.indexEligibility": "not_eligible_noindex",
        "pages.3.crawl": "http_failure",
        "pages.3.findings": [],
        "pages.1.incomingSources": [origin + "/", origin + "/b"],
        "pages.2.incomingEvidence": "unknown_incomplete_scope",
        "linkReview.1.status": "observed_missing",
        "linkReview.1.sources": [origin + "/", origin + "/b"],
        "sourceCoverage": "incomplete"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "CrawlNative" + str(len(cases)).zfill(5)
        w["name"] = "Crawl SEO synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, expected))
    variant("robots_unavailable", lambda f: f["robots"].update(httpStatus=503), {
        "robots.status": "http_unavailable",
        "counts.robotsUnknown": 4,
        "counts.planned": 0,
        "requests": [],
        "sourceCoverage": "incomplete"})
    variant("robots_blocked", lambda f: f["robots"]["decisions"][2].update(allowed=False), {
        "counts.planned": 3,
        "counts.robotsBlocked": 1,
        "pages.2.crawl": "not_planned_robots_blocked",
        "pages.1.incomingSources": [origin + "/"]})
    variant("sitemap_failure", lambda f: f["sitemap"].update(httpStatus=503), {
        "sitemap.status": "http_unavailable",
        "counts.discovered": 1,
        "counts.planned": 1,
        "sourceCoverage": "incomplete"})
    variant("response_mismatch", lambda f: f["responses"][1].update(url=origin + "/b"), {
        "pages.1.crawl": "invalid_response_identity",
        "pages.1.indexEligibility": "unknown",
        "counts.rejectedResponses": 1,
        "sourceCoverage": "incomplete"})
    variant("missing_response", lambda f: f["responses"].pop(1), {
        "pages.1.crawl": "not_observed",
        "pages.1.indexEligibility": "unknown",
        "sourceCoverage": "incomplete"})
    variant("not_modified", lambda f: f["responses"][1].update(status=304), {
        "pages.1.crawl": "not_modified_unverified",
        "pages.1.indexEligibility": "unknown",
        "pages.1.findings": []})
    variant("complete_fixture", lambda f: f["responses"][3].update(status=200), {
        "sourceCoverage": "complete_selected_fixture",
        "counts.htmlParsed": 4,
        "pages.2.incomingEvidence": "no_incoming_in_complete_fixture"})
    def add_unselected(f):
        f["responses"][3]["status"] = 200
        f["responses"][0]["internalLinks"].append(origin + "/not-planned")
    variant("unselected_link_target", add_unselected, {
        "counts.linkTargetsOutsideSelected": 1,
        "sourceCoverage": "incomplete",
        "pages.2.incomingEvidence": "unknown_incomplete_scope"})
    variant("invalid_timeout", lambda f: f["config"].update(timeoutMs=-1), {
        "status": "invalid_input",
        "requests": []})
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
    with tempfile.TemporaryDirectory(prefix="n8n-crawl-seo-") as folder:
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
    print(json.dumps({"scope": "Native isolated n8n synthetic crawl coverage rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "network_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
