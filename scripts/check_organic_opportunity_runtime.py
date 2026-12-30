"""Disposable native n8n rehearsal of the independent organic opportunity candidate."""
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
SOURCE = "examples/content-keyword-fixtures/organic-opportunity-candidate/workflow.json"
TERMINAL = "Prioritize observed organic opportunities"
SEED_PREFIX = "// Synthetic content and query-page evidence only.\nreturn [{json:"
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
    origin = "https://keyword-fixture.invalid"
    cases = [("baseline", source, {
        "status": "fixture_review", "reviewOnly": True,
        "windows.current.start": "2026-11-30", "windows.previous.end": "2026-11-29",
        "queueCount": 5, "queue.0.page": origin + "/a", "queue.0.priority": 1,
        "queue.0.clicks": 0, "queue.0.impressions": 500,
        "queue.1.comparison.clickDelta": -7, "queue.1.comparison.positionDelta": 5,
        "queue.2.ctr": 0.01, "queue.3.comparison.status": "not_observed_previous_sample",
        "queue.4.query": "عقار تجريبي",
        "unobservedPrevious.0.status": "not_observed_current_sample",
        "overlapReview.0.pages": [origin + "/a", origin + "/b"],
        "content.pages.0.claims.0.verified": False,
        "content.pages.1.unknown": ["full_content_review"],
        "content.pages.2.claims.0.disposition": "human_evidence_review_required"})]
    def variant(name, change, expected):
        fixture = copy.deepcopy(payload)
        change(fixture)
        w = copy.deepcopy(source)
        w["id"] = "OrganicNative" + str(len(cases)).zfill(4)
        w["name"] = "Organic SEO synthetic " + name
        w["nodes"][1]["parameters"]["jsCode"] = SEED_PREFIX + json.dumps(fixture) + SEED_SUFFIX
        assert w["nodes"][2] == terminal
        assert_safe(w)
        cases.append((name, w, expected))
    variant("queue_cap", lambda f: f.update(queueLimit=1), {
        "queueCount": 5, "deferredCount": 4, "queue.0.priority": 1,
        "overlapReview.0.pages": [origin + "/a", origin + "/b"]})
    variant("prior_unavailable", lambda f: f["gsc"].update(previous={"status":"unavailable"}), {
        "gsc.previous.status": "unavailable",
        "queue.0.comparison.status": "baseline_unavailable",
        "unobservedPrevious": []})
    variant("prior_scope_mismatch", lambda f: f["gsc"]["previous"].update(country="AE"), {
        "gsc.previous.status": "invalid",
        "queue.0.comparison.status": "baseline_unavailable"})
    variant("current_unavailable", lambda f: f["gsc"].update(current={"status":"unavailable"}), {
        "gsc.current.status": "unavailable", "queue": [],
        "content.status": "supplied", "content.pages.0.claims.0.verified": False})
    variant("empty_current", lambda f: f["gsc"]["current"].update(rows=[]), {
        "gsc.current.status": "no_report_rows", "queue": [],
        "unobservedPrevious": []})
    variant("invalid_ctr", lambda f: f["gsc"]["current"]["rows"][1].update(ctr=1), {
        "gsc.current.status": "invalid_rows", "queue": [], "content.status": "supplied"})
    variant("duplicate_row", lambda f: f["gsc"]["current"]["rows"].append(f["gsc"]["current"]["rows"][0]), {
        "gsc.current.status": "invalid_rows", "queue": []})
    variant("prior_zero", lambda f: f["gsc"]["previous"]["rows"][0].update(clicks=0, ctr=0), {
        "queue.0.comparison.relativeClickChange": None,
        "queue.0.comparison.status": "matched_observed_pair", "queue.0.priority": 1})
    variant("duplicate_content", lambda f: f["pages"].append(f["pages"][0]), {
        "content.status": "invalid", "content.pages": [], "queueCount": 5,
        "queue.0.contentEvidence": "not_supplied"})
    variant("missing_word_count", lambda f: f["pages"][0].pop("wordCount"), {
        "content.pages.0.unknown": ["word_count"],
        "content.pages.0.tags": ["claim_evidence_review"],
        "content.pages.0.claims.0.verified": False})
    variant("invalid_queue_limit", lambda f: f.update(queueLimit=101), {
        "status": "invalid_input", "queue": [], "reviewOnly": True})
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
    with tempfile.TemporaryDirectory(prefix="n8n-organic-seo-") as folder:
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
    print(json.dumps({"scope": "Native isolated n8n synthetic organic opportunity rehearsal only",
                      "n8n_version": version, "workflow_sha256": fingerprint,
                      "passes": len(rows), "cases": rows,
                      "assertion_count": sum(len(c[2]) for c in cases),
                      "production_changes": False, "provider_requests": 0}, indent=2))

if __name__ == "__main__":
    main()
