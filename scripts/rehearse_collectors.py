"""Execute four exported analytics collector graphs in a disposable n8n runtime."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import tempfile

from rehearse_uptime import node_output, run_n8n


INPUT = {"Website_ID": "sample-site", "Domain": "example.test"}
LIGHTHOUSE = {"categories": {"performance": {"score": 0.82}}}
COLLECTORS = {
    "14-ga4-daily-collector": (
        "GA4 Report (Last 3 Days)", "Build GA4 Rows", "Upsert GA4_Daily", "GA4_Property_ID", "12345",
        [("valid", {"date": "20261201", "sessions": "17", "totalUsers": "12"},
          {"Date": "2026-12-01", "Sessions": 17, "Users": 12}, "Status OK")],
    ),
    "15-gsc-daily-collector": (
        "GSC Search Analytics", "Build GSC Rows", "Upsert GSC_Daily", "GSC_Property", "sc-domain:example.test",
        [("valid", {"rows": [{"keys": ["2026-12-01"], "clicks": 3, "impressions": 12, "ctr": 0.25, "position": 2}]},
          {"Date": "2026-12-01", "Clicks": 3, "Impressions": 12, "CTR": 0.25, "Position": 2}, "Status OK"),
         ("no-data", {"statusCode": 200, "body": {}}, {}, "GSC no data or error"),
         ("upstream-error", {"statusCode": 429, "body": {"error": {"message": "fixture quota"}}},
          {}, "GSC no data or error")],
    ),
    "17-pagespeed-monitor": (
        "PageSpeed Insights", "Extract Scores", "Upsert PageSpeed", "Domain", "example.test",
        [("valid", {"lighthouseResult": LIGHTHOUSE}, {"Performance_Score": 82}, "Status OK"),
         ("upstream-error", {"error": {"message": "fixture upstream unavailable"}},
          {"Performance_Score": None}, "Status Upstream Error")],
    ),
    "18-keyword-ranking": (
        "SERP Search", "Find Rank", "Upsert Keyword_Rankings", "Keyword", "sample keyword",
        [("valid", {"organic_results": [
            {"position": 1, "link": "https://other.test/mentions/example.test"},
            {"position": 2, "link": "https://another.test/"},
            {"position": 3, "link": "https://www.example.test/article"},
        ]}, {"Position": 3, "Found": True}, "Status OK"),
         ("absent", {"organic_results": [{"position": 1, "link": "https://other.test/"}]},
          {"Position": None, "Found": False}, "Status OK"),
         ("upstream-error", {"statusCode": 503, "body": {"error": "fixture provider failure"}},
          {}, "Status Upstream Error")],
    ),
}


def set_fixture(name, value, node_id, position):
    return {
        "id": node_id, "name": name, "type": "n8n-nodes-base.set", "typeVersion": 3.4, "position": position,
        "parameters": {"mode": "raw", "jsonOutput": json.dumps(value), "options": {}},
    }


def make_workflow(source, workflow_id, request, response, upstream, sink):
    workflow = json.loads(source)
    workflow.update(id=workflow_id, active=False)
    nodes = {node["name"]: node for node in workflow["nodes"]}
    entry = nodes["Execute Workflow Trigger"]
    entry.update(set_fixture(entry["name"], request, entry["id"], entry["position"]))
    provider = nodes[upstream]
    provider.update(set_fixture(upstream, response, provider["id"], provider["position"]))
    provider.pop("credentials", None)
    writer = nodes[sink]
    writer.update(type="n8n-nodes-base.noOp", typeVersion=1, parameters={})
    writer.pop("credentials", None)
    workflow["nodes"].append({
        "id": "1312eedf-e9c6-4a3d-83d3-3f3f4bca734d", "name": "Start fixture",
        "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [-600, 0], "parameters": {},
    })
    workflow["connections"]["Start fixture"] = {
        "main": [[{"node": entry["name"], "type": "main", "index": 0}]],
    }
    verify_local_workflow(workflow)
    return workflow


def verify_local_workflow(workflow):
    allowed = {"manualTrigger", "set", "noOp", "if", "code"}
    for node in workflow["nodes"]:
        if node["type"] not in {f"n8n-nodes-base.{kind}" for kind in allowed} or node.get("credentials"):
            raise RuntimeError(f"Unexpected node or credential in fixture: {node['name']}")


def inspect(result, key, scenario, expected_fields, expected_status):
    upstream, transform, sink, *_ = COLLECTORS[key]
    runs = result["data"]["resultData"]["runData"]
    statuses = set(runs) & {"Status OK", "Status Skipped", "Status Upstream Error", "GSC no data or error"}
    if statuses != {expected_status}:
        raise RuntimeError(f"{key}/{scenario}: unexpected statuses {sorted(statuses)}")
    should_write = expected_status == "Status OK"
    should_read = expected_status != "Status Skipped"
    if (sink in runs) != should_write or (upstream in runs) != should_read:
        raise RuntimeError(f"{key}/{scenario}: unexpected boundary traversal")
    observed = {}
    if expected_fields:
        row = node_output(result, transform)
        observed = {field: row[field] for field in expected_fields}
        if observed != expected_fields:
            raise RuntimeError(f"{key}/{scenario}: expected {expected_fields}, observed {observed}")
    status = node_output(result, expected_status)
    expected_ok = should_write or (key == "15-gsc-daily-collector" and scenario == "no-data")
    if status.get("ok") is not expected_ok:
        raise RuntimeError(f"{key}/{scenario}: inconsistent status flag")
    return {"scenario": scenario, "status": expected_status, "reached_sink": should_write, "fields": observed}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n8n", default="n8n")
    p.add_argument("--workflows", type=Path, default=Path("workflows"))
    args = p.parse_args()
    exe = shutil.which(args.n8n)
    if not exe:
        p.error("Install n8n or provide its executable with --n8n.")
    workflows, cases, reports = [], [], {}
    for key, (upstream, _, sink, required, value, samples) in COLLECTORS.items():
        source = (args.workflows / key / "workflow.json").read_bytes()
        reports[key] = {"source_sha256": hashlib.sha256(source).hexdigest(), "observations": []}
        for label, response, expect, status in [*samples, ("missing-input", {}, {}, "Status Skipped")]:
            identifier = f"collector-{key[:2]}-{label}"
            request = {**INPUT, required: "" if label == "missing-input" else value}
            workflows.append(make_workflow(source, identifier, request, response, upstream, sink))
            cases.append((identifier, key, label, expect, status))

    with tempfile.TemporaryDirectory(prefix="n8n-collectors-") as directory:
        with socket.socket() as broker:
            broker.bind(("127.0.0.1", 0))
            port = str(broker.getsockname()[1])
        env = {**os.environ, "N8N_USER_FOLDER": directory, "N8N_DIAGNOSTICS_ENABLED": "false",
               "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
               "N8N_LOG_LEVEL": "info", "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": port,
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        fixture_file = Path(directory) / "workflows.json"
        fixture_file.write_text(json.dumps(workflows))
        run_n8n(exe, env, "import:workflow", f"--input={fixture_file}")
        for identifier, key, label, expect, status in cases:
            lines = run_n8n(exe, env, "execute", f"--id={identifier}", "--rawOutput").strip().splitlines()
            result = json.loads("\n".join(lines[lines.index("{"):]))
            reports[key]["observations"].append(inspect(result, key, label, expect, status))
    print(json.dumps({
        "n8n_version": version, "environment": "local n8n with synthetic provider data",
        "simulated_boundaries": ["collector input", "provider response", "Google Sheets writer"],
        "case_count": len(cases), "collectors": reports,
    }, indent=2))


if __name__ == "__main__":
    main()
