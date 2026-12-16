"""Run the traffic orchestrator and five genuine n8n collector exports with local fixtures."""

import hashlib
import json
from pathlib import Path
import shutil

from rehearse_traffic_inventory_controller import (
    COLLECTORS, TRANSFORM, WORKFLOW, capture_fields, check_execution, decode_execution, run_controller,
)


SOURCES = {
    "ga4": ("14-ga4-daily-collector", "GA4 Report (Last 3 Days)", "Upsert GA4_Daily"),
    "gsc": ("15-gsc-daily-collector", "GSC Search Analytics", "Upsert GSC_Daily"),
    "uptime": ("16-uptime-monitor", "Check Website", "Log Downtime Alert"),
    "pagespeed": ("17-pagespeed-monitor", "PageSpeed Insights", "Upsert PageSpeed"),
    "keyword": ("18-keyword-ranking", "SERP Search", "Upsert Keyword_Rankings"),
}
RESPONSES = {
    "ga4": """
if (id === 'site-21') throw new Error('Synthetic GA4 provider crash');
return { date: '20261201', sessions: '17', totalUsers: '12' };
""",
    "gsc": """
if (id === 'site-01') return { statusCode: 200, body: {} };
if (id === 'site-02') return { statusCode: 429, body: { error: { message: 'fixture quota' } } };
return { statusCode: 200, body: { rows: [{ keys: ['2026-12-01'], clicks: 3, impressions: 12, position: 2 }] } };
""",
    "uptime": "return { statusCode: id === 'site-11' ? 503 : 200 };",
    "pagespeed": """
if (id === 'site-11') return { error: { message: 'fixture PageSpeed unavailable' } };
return { lighthouseResult: { categories: { performance: { score: 0.82 } } } };
""",
    "keyword": """
if (id === 'site-11') return { statusCode: 503, body: { error: 'fixture keyword failure' } };
return { organic_results: [
  { position: 1, link: 'https://unrelated.invalid/' + domain },
  { position: 3, link: 'https://' + domain + '/result' }
] };
""",
}


def collector_fixture(source, identifier, key):
    workflow = json.loads(source)
    if workflow["active"]:
        raise RuntimeError(f"Expected an inactive export for {key}.")
    workflow.update(id=identifier, active=False)
    nodes = {node["name"]: node for node in workflow["nodes"]}
    _, upstream_name, writer_name = SOURCES[key]
    upstream = nodes[upstream_name]
    upstream.update(type="n8n-nodes-base.code", typeVersion=2, parameters={
        "jsCode": "const { Website_ID: id, Domain: domain } = $input.first().json;\n"
                  "const response = (() => {\n" + RESPONSES[key].strip() + "\n})();\n"
                  "return [{ json: response }];",
    })
    writer = nodes[writer_name]
    columns = writer["parameters"]["columns"]
    types = {column["id"]: column["type"] for column in columns["schema"]}
    capture_fields(writer, {name: (value, types[name]) for name, value in columns["value"].items()})
    allowed = {"executeWorkflowTrigger", "if", "set", "code"}
    for node in workflow["nodes"]:
        if node["type"] not in {f"n8n-nodes-base.{kind}" for kind in allowed} or node.get("credentials"):
            raise RuntimeError(f"Unrecognized or connected collector node: {node['name']}")
    return workflow


def inspect(raw, case, batches, expected, log_failure):
    report = check_execution(raw, case, batches, expected, log_failure,
                             keyword_error="Keyword provider returned an error or invalid payload")
    if case != "mixed-two-batches":
        return report

    result = decode_execution(raw)
    runs = result.get("data", result)["resultData"]["runData"]
    sites = {
        item["json"]["Website_ID"]: item["json"] for batch in runs[TRANSFORM]
        for item in batch["data"]["main"][0]
    }
    first, quota, outage = (sites[name] for name in ("site-01", "site-02", "site-11"))
    observed = {
        "ga4_rows": first["details"]["ga4"]["rows_written"],
        "gsc_no_rows_is_success": first["details"]["gsc"]["ok"],
        "gsc_error_is_failure": quota["details"]["gsc"]["ok"] is False,
        "uptime_http_status": outage["details"]["uptime"]["status_code"],
        "pagespeed_score": first["details"]["pagespeed"]["performance_score"],
        "pagespeed_error_is_failure": outage["details"]["pagespeed"]["ok"] is False,
        "keyword_position": int(first["keyword_position"]),
        "keyword_error_is_failure": outage["details"]["keyword"]["ok"] is False,
    }
    if observed != {
        "ga4_rows": 1, "gsc_no_rows_is_success": True, "gsc_error_is_failure": True,
        "uptime_http_status": 503, "pagespeed_score": 82, "pagespeed_error_is_failure": True,
        "keyword_position": 3, "keyword_error_is_failure": True,
    }:
        raise RuntimeError(f"Unexpected exported collector outcomes: {observed}")
    return {**report, "collector_observations": observed}


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    source = WORKFLOW.read_bytes()
    exported = json.loads(source)
    if exported["active"]:
        raise SystemExit("Expected an inactive controller export.")
    fingerprints = {"controller": hashlib.sha256(source).hexdigest()}
    collectors = []
    for identifier, key in COLLECTORS.values():
        path = Path("workflows") / SOURCES[key][0] / "workflow.json"
        data = path.read_bytes()
        fingerprints[key] = hashlib.sha256(data).hexdigest()
        collectors.append(collector_fixture(data, identifier, key))
    version, cases = run_controller(exe, exported, collectors, inspect)
    print(json.dumps({
        "n8n_version": version, "workflow_sha256": fingerprints["controller"],
        "source_sha256": fingerprints,
        "scope": "Native controller and five native collector exports. Provider responses are fixtures; Sheets and Slack are capture nodes.",
        "cases": cases,
    }, indent=2))


if __name__ == "__main__":
    main()
