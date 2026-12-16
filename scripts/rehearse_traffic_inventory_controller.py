"""Rehearse the exported traffic controller with five synthetic n8n subworkflows."""

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from rehearse_uptime import node_output, run_n8n


WORKFLOW = Path("workflows/19-master-traffic-orchestrator/workflow.json")
TRANSFORM = "Combine Website Status"
KPI = "KPI Engine"
LOGGER = "Append Workflow_Log"
SLACK = "Daily Slack Summary"
COLLECTORS = {
    "WF-02 GA4 Daily": ("fixture-ga4", "ga4"),
    "WF-04 GSC Daily": ("fixture-gsc", "gsc"),
    "WF-06 Uptime": ("fixture-uptime", "uptime"),
    "WF-07 PageSpeed": ("fixture-pagespeed", "pagespeed"),
    "WF-08 Keyword": ("fixture-keyword", "keyword"),
}


def fixture_subworkflow(name, key, field_names):
    source = f"""
const item = $input.first().json;
const key = {json.dumps(key)};
const fields = {json.dumps(field_names)};
if (fields.some(field => typeof item[field] !== 'string' || !item[field])) {{
  throw new Error('Controller did not map the fixture inputs for ' + key);
}}
const id = item.Website_ID;
if (key === 'ga4' && id === 'site-21') throw new Error('Synthetic collector crash');
if (key === 'keyword' && id === 'site-11') return [];
if (key === 'uptime' && id === 'site-30') return [{{ json: {{ Website_ID: 'site-31', status: 'Down', ok: true }} }}];
const status = {{ Website_ID: id, ok: true }};
if (key === 'gsc' && id === 'site-01') status.message = 'Fixture has no search rows';
if (key === 'gsc' && id === 'site-02') Object.assign(status, {{ ok: false, message: 'Fixture provider quota error' }});
if (key === 'uptime') status.status = id === 'site-11' ? 'Down' : 'Up';
if (key === 'keyword') status.position = 3;
return [{{ json: status }}];
""".strip()
    return {
        "id": name, "name": name, "active": False, "settings": {"executionOrder": "v1"},
        "nodes": [
            {"id": name + "-entry", "name": "Input", "type": "n8n-nodes-base.executeWorkflowTrigger",
             "typeVersion": 1.1, "position": [0, 0],
             "parameters": {"workflowInputs": {"values": [{"name": field} for field in field_names]}}},
            {"id": name + "-response", "name": "Synthetic collector response", "type": "n8n-nodes-base.code",
             "typeVersion": 2, "position": [200, 0], "parameters": {"jsCode": source}},
        ],
        "connections": {"Input": {"main": [[{"node": "Synthetic collector response", "type": "main", "index": 0}]]}},
    }


def capture_fields(node, fields):
    node.update(type="n8n-nodes-base.set", typeVersion=3.4, parameters={
        "assignments": {"assignments": [
            {"id": name, "name": name, "value": value, "type": kind}
            for name, (value, kind) in fields.items()
        ]},
        "options": {},
    })


def fixture_controller(exported, name, websites, log_failure):
    controller = deepcopy(exported)
    controller.update(id=name, name=name, active=False)
    nodes = {node["name"]: node for node in controller["nodes"]}
    nodes["Daily 06:00 Asia/Dubai"].update(type="n8n-nodes-base.manualTrigger", typeVersion=1, parameters={})
    nodes["Read Websites Tab"].update(type="n8n-nodes-base.code", typeVersion=2, parameters={
        "jsCode": "return " + json.dumps([{"json": row} for row in websites]) + ";",
    })
    if log_failure:
        nodes[LOGGER].update(type="n8n-nodes-base.code", typeVersion=2, parameters={
            "jsCode": "throw new Error('Synthetic log destination unavailable');",
        })
    else:
        log_fields = nodes[LOGGER]["parameters"]["columns"]
        types = {column["id"]: column["type"] for column in log_fields["schema"]}
        capture_fields(nodes[LOGGER], {name: (value, types[name]) for name, value in log_fields["value"].items()})
    capture_fields(nodes[SLACK], {"text": (nodes[SLACK]["parameters"]["text"], "string")})

    for collector, (identifier, _) in COLLECTORS.items():
        nodes[collector]["parameters"]["workflowId"]["value"] = identifier
    allowed = {"manualTrigger", "code", "filter", "if", "splitInBatches", "merge", "executeWorkflow", "set"}
    for node in controller["nodes"]:
        if node["type"] not in {f"n8n-nodes-base.{kind}" for kind in allowed} or node.get("credentials"):
            raise RuntimeError(f"Unrecognized or connected fixture node: {node['name']}")
    return controller


def website(row, active=True):
    return {"Website_ID": f"site-{row:02}", "Domain": f"site-{row:02}.example.invalid", "Active": active,
            "GA4_Property_ID": "12345", "GSC_Property": "sc-domain:example.invalid", "Keyword": "fixture search"}


def decode_execution(raw):
    lines = raw.strip().splitlines()
    return json.loads("\n".join(lines[lines.index("{"):]))


def check_execution(raw, case, expected_batches, expected, log_failure=False,
                    keyword_error="Collector returned no status for this website"):
    result = decode_execution(raw)
    data = result.get("data", result)["resultData"]
    if data.get("error"):
        raise RuntimeError(f"{case}: {data['error'].get('message')}")
    runs = data["runData"]
    batches = [[item["json"] for item in run["data"]["main"][0]] for run in runs.get(TRANSFORM, [])]
    actual_batches = [[row["Website_ID"] for row in batch] for batch in batches]
    if actual_batches != expected_batches:
        raise RuntimeError(f"{case}: unexpected website IDs by batch: {actual_batches}")
    for collector in COLLECTORS:
        if len(runs.get(collector, [])) != len(expected_batches):
            raise RuntimeError(f"{case}: unexpected number of {collector} batches")
    kpi = node_output(result, KPI)
    fields = ("websites_processed", "sites_down", "sites_with_errors", "errors_count", "status")
    observed = {field: kpi[field] for field in fields}
    if observed != dict(zip(fields, expected, strict=True)):
        raise RuntimeError(f"{case}: unexpected KPIs {observed}")
    if any(len(runs.get(sink, [])) != 1 for sink in (KPI, LOGGER, SLACK)):
        raise RuntimeError(f"{case}: expected one summary and one execution at each output")
    if log_failure:
        logged = node_output(result, LOGGER)
        if "Synthetic log destination unavailable" not in json.dumps(logged):
            raise RuntimeError(f"{case}: did not exercise the log error")
    elif node_output(result, LOGGER) != {
        "Run_At": kpi["run_at"], "Errors_Count": kpi["errors_count"],
        "Status": kpi["status"], "Websites_Processed": kpi["websites_processed"],
    }:
        raise RuntimeError(f"{case}: workflow log mapping diverged from the KPI summary")
    message = node_output(result, SLACK)["text"]
    for fragment in (f"Websites processed: {kpi['websites_processed']}", f"Status: {kpi['status']}",
                     f"Sites down: {kpi['sites_down']} | With errors: {kpi['sites_with_errors']}"):
        if fragment not in message:
            raise RuntimeError(f"{case}: missing Slack summary detail {fragment}")
    alerts = [(alert["Website_ID"], alert["type"]) for alert in kpi["alerts"]]
    if case == "mixed-two-batches":
        if alerts != [("site-11", "Uptime"), ("site-02", "Collector"), ("site-11", "Collector")]:
            raise RuntimeError(f"Wrong alert association: {alerts}")
        if any(f"{site} (" not in message for site, _ in alerts):
            raise RuntimeError("Slack message omitted a site with an alert.")
        by_id = {row["Website_ID"]: row for batch in batches for row in batch}
        if by_id["site-01"]["collectors_error"] != 0 or by_id["site-02"]["details"]["gsc"]["ok"] is not False:
            raise RuntimeError("The controller confused valid no-data and provider errors.")
        if by_id["site-11"]["details"]["keyword"]["message"] != keyword_error:
            raise RuntimeError("Missing keyword status did not remain associated with site-11.")
    elif case == "collector-crash":
        if alerts != [("site-21", "Collector")] or "Collector issues: GA4" not in message:
            raise RuntimeError(f"Thrown child error was not attributed once to the GA4 site: {alerts}")
        by_id = {row["Website_ID"]: row for batch in batches for row in batch}
        ga4 = by_id["site-21"]["details"]["ga4"]
        if ga4 != {"ok": False, "message": "Collector execution failed; see the n8n execution details"}:
            raise RuntimeError(f"The child crash was lost or forwarded unsanitized: {ga4}")
        if by_id["site-20"]["collectors_error"] or by_id["site-22"]["collectors_error"]:
            raise RuntimeError("A sibling site inherited the thrown child error.")
        if "Synthetic" in message:
            raise RuntimeError("The outgoing summary included raw child error details.")
    elif case == "mismatched-identity":
        by_id = {row["Website_ID"]: row for batch in batches for row in batch}
        first, neighbor = by_id["site-30"], by_id["site-31"]
        if first["details"]["uptime"] != {
            "ok": False, "message": "Collector returned a missing or mismatched website ID",
        } or first["uptime_status"] != "Unknown":
            raise RuntimeError("The foreign uptime response was accepted for the source website.")
        if neighbor["uptime_status"] != "Up" or neighbor["collectors_error"]:
            raise RuntimeError("The mismatched response contaminated the neighboring website.")
        if alerts != [("site-30", "Collector")] or "Collector issues: Uptime" not in message:
            raise RuntimeError(f"Wrong mismatched-identity alert: {alerts}")
    elif alerts or "No alerts." not in message:
        raise RuntimeError(f"{case}: unexpected alerts")
    return {"case": case, "website_ids_by_batch": actual_batches, **observed,
            "alert_sites": [{"website_id": site, "type": kind} for site, kind in alerts],
            "log_output": "simulated failure" if log_failure else "mapped",
            "slack_summary": "captured", "summary_count": 1}


def controller_cases():
    return [
        ("healthy", [website(1)], [["site-01"]], (1, 0, 0, 0, "Healthy"), False),
        ("mixed-two-batches", [*(website(row) for row in range(1, 12)), website(12, False)],
         [[f"site-{row:02}" for row in range(1, 11)], ["site-11"]], (11, 1, 2, 3, "Issues detected"), False),
        ("collector-crash", [website(20), website(21), website(22)], [["site-20", "site-21", "site-22"]],
         (3, 0, 1, 1, "Issues detected"), False),
        ("inactive", [website(1, False)], [], (0, 0, 0, 0, "No active websites"), False),
        ("log-failure", [website(1)], [["site-01"]], (1, 0, 0, 0, "Healthy"), True),
    ]


def run_controller(exe, exported, collectors, check=check_execution, *, include_identity_fixture=False):
    cases = controller_cases()
    if include_identity_fixture:
        cases.append(("mismatched-identity", [website(30), website(31)], [["site-30", "site-31"]],
                      (2, 0, 1, 1, "Issues detected"), False))
    controllers = [fixture_controller(exported, case, rows, fail) for case, rows, _, _, fail in cases]
    results = []
    with tempfile.TemporaryDirectory(prefix="n8n-traffic-controller-") as folder:
        env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "TMP", "TEMP") if key in os.environ}
        env.update(N8N_USER_FOLDER=folder, N8N_DIAGNOSTICS_ENABLED="false",
                   N8N_VERSION_NOTIFICATIONS_ENABLED="false", N8N_TEMPLATES_ENABLED="false",
                   N8N_USE_WORKFLOW_PUBLICATION_SERVICE="false", N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true")
        fixture = Path(folder) / "fixture.json"
        fixture.write_text(json.dumps([*collectors, *controllers]))
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        run_n8n(exe, env, "import:workflow", f"--input={fixture}")
        for collector in collectors:
            run_n8n(exe, env, "publish:workflow", f"--id={collector['id']}")
        for case, _, batches, expected, failure in cases:
            raw = run_n8n(exe, env, "execute", f"--id={case}", "--rawOutput")
            results.append(check(raw, case, batches, expected, failure))
    return version, results


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    source = WORKFLOW.read_bytes()
    exported = json.loads(source)
    if exported["active"]:
        raise SystemExit("Expected an inactive controller export.")
    nodes = {node["name"]: node for node in exported["nodes"]}
    collectors = [
        fixture_subworkflow(identifier, key, list(nodes[collector]["parameters"]["workflowInputs"]["value"]))
        for collector, (identifier, key) in COLLECTORS.items()
    ]
    version, results = run_controller(exe, exported, collectors, include_identity_fixture=True)
    print(json.dumps({"n8n_version": version, "workflow_sha256": hashlib.sha256(source).hexdigest(),
                      "scope": "Native controller and Execute Workflow calls to five synthetic collectors. Sheets and Slack are capture nodes.",
                      "cases": results}, indent=2))

if __name__ == "__main__":
    main()
