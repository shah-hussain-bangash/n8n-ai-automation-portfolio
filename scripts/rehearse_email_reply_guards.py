"""Rehearse the email reply guards in n8n with simulated service boundaries."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from rehearse_uptime import run_n8n

EXPORT = Path("workflows/03-email-reply-management/workflow.json")
MAIL = "Email Trigger (IMAP)"
LOOKUP = "Google Sheets Get Row(s)"
UPDATE = "Google Sheets Update Row"
MODEL = "OpenAI - Analyze Reply"
PARSE = "Parse AI Response"
AUDIT = "Append to Audit Log"
REVIEW = "Slack Alert - Lead Not Found"
EMAIL = "lead@example.invalid"
LEAD = {"Lead ID": "lead-17", "Email": EMAIL, "Lead Status": "New"}
CALLBACK = "Update Lead Status (Callback Needed)"
LOST = "Update Lead Status (Lost)"

# Lead lookup cases run with otherwise valid model output.
CASES = {
    "not-a-reply": ([], None, None),
    "ambiguous-lead": ([LEAD, {**LEAD, "Lead ID": "lead-18"}], None, REVIEW),
    "wrong-email": ([{**LEAD, "Email": "different@example.invalid"}], None, REVIEW),
    "lookup-error": ([{"error": "Unavailable"}], None, REVIEW),
    "unknown-confidence": ([LEAD], {"intent": "Not Interested"}, None),
    "low-confidence": ([LEAD], {"intent": "Not Interested", "confidence": 79}, None),
    "invalid-confidence": ([LEAD], {"intent": "Not Interested", "confidence": 101}, None),
    "model-error": ([LEAD], {"error": "Unavailable"}, None),
    "callback-at-threshold": ([LEAD], {"intent": "Callback Needed", "confidence": 80}, CALLBACK),
    "confident-lost": ([LEAD], {"intent": "Not Interested", "confidence": 95}, LOST),
}


def source_rows(rows):
    return "return " + json.dumps([{"json": row} for row in rows]) + ";"


def make_fixture(body, case, lead_rows, classification):
    workflow = json.loads(body)
    workflow["id"] = f"email-guards-{case}"
    nodes = {node["name"]: node for node in workflow["nodes"]}

    def fixture(name, rows):
        nodes[name].update(
            type="n8n-nodes-base.code", typeVersion=2,
            parameters={"jsCode": source_rows(rows)},
        )

    workflow["nodes"].append({
        "id": "da04d756-245c-4e79-91d8-f7c53df4ae94", "name": "Start fixture",
        "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1,
        "position": [-600, 0], "parameters": {},
    })
    workflow["connections"]["Start fixture"] = {"main": [[{"node": MAIL, "type": "main", "index": 0}]]}
    fixture(MAIL, [{
        "from": {"value": [{"address": EMAIL, "name": "Fixture lead"}]},
        "subject": "New enquiry" if case == "not-a-reply" else "Re: enquiry",
        "textPlain": "Could you call tomorrow?",
        "messageId": "<fixture-reply@example.invalid>",
    }])
    fixture(LOOKUP, lead_rows or [{}])
    fixture(UPDATE, [{**LEAD, "Customer Reply": "Could you call tomorrow?"}])
    classification = classification or {"intent": "Callback Needed", "confidence": 95}
    model_output = classification if "error" in classification else {
        "output": [{"content": [{"text": json.dumps(classification)}]}]
    }
    fixture(MODEL, [model_output])
    for node in workflow["nodes"]:
        if node["type"] in {
            "n8n-nodes-base.googleSheets", "n8n-nodes-base.slack", "n8n-nodes-base.googleCalendar",
        }:
            node.update(type="n8n-nodes-base.noOp", typeVersion=1, parameters={})
        node.pop("credentials", None)
    safe_types = {
        "n8n-nodes-base.manualTrigger", "n8n-nodes-base.code", "n8n-nodes-base.if",
        "n8n-nodes-base.noOp", "n8n-nodes-base.switch",
    }
    if any(node["type"] not in safe_types for node in workflow["nodes"]):
        raise RuntimeError("Fixture contains a non-local node")
    return workflow


def check_run(case, run, expected_route):
    update_routes = {key for key in run if key.startswith("Update Lead Status")}
    expected_update_routes = {expected_route} if expected_route in {CALLBACK, LOST} else set()
    if update_routes != expected_update_routes:
        raise RuntimeError(f"{case}: found status updates {update_routes}, expected {expected_update_routes}")
    if case == "not-a-reply":
        if "Ignore Email (Not a Reply)" not in run or any(key in run for key in (LOOKUP, UPDATE, MODEL, AUDIT)):
            raise RuntimeError(f"{case}: intake did not stop before lookup")
        return "ignored"
    if expected_route == REVIEW:
        if REVIEW not in run or any(key in run for key in (UPDATE, MODEL, AUDIT)):
            raise RuntimeError(f"{case}: unresolved lookup reached a downstream step")
        return "crm-review"
    if any(key not in run for key in (UPDATE, MODEL, PARSE, AUDIT)):
        raise RuntimeError(f"{case}: required reply steps were skipped")
    intent = run[PARSE][0]["data"]["main"][0][0]["json"]["Intent"]
    expected_intent = {CALLBACK: "Callback Needed", LOST: "Not Interested"}.get(expected_route, "Needs Review")
    if intent != expected_intent:
        raise RuntimeError(f"{case}: unexpected parsed intent {intent}")
    return intent


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    body = EXPORT.read_bytes()
    results = []
    with tempfile.TemporaryDirectory(prefix="n8n-email-reply-") as folder:
        env = {
            **os.environ, "N8N_USER_FOLDER": folder, "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
            "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
        }
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        workflows = [make_fixture(body, case, rows, classification) for case, (rows, classification, _) in CASES.items()]
        fixture_file = Path(folder) / "fixtures.json"
        fixture_file.write_text(json.dumps(workflows))
        run_n8n(exe, env, "import:workflow", f"--input={fixture_file}")
        for (case, (_, _, route)), fixture in zip(CASES.items(), workflows, strict=True):
            lines = run_n8n(exe, env, "execute", f"--id={fixture['id']}", "--rawOutput").strip().splitlines()
            response = json.loads("\n".join(lines[lines.index("{"):]))
            result = response.get("data", response)["resultData"]
            if result.get("error"):
                raise RuntimeError(f"{case}: {result['error'].get('message', 'execution error')}")
            run = result["runData"]
            outcome = check_run(case, run, route)
            results.append({
                "case": case, "outcome": outcome, "reply_metadata_write_reached": UPDATE in run,
                "status_update_reached": route in {CALLBACK, LOST},
            })
    print(json.dumps({
        "scope": "Native n8n gates, routing and audit branch with synthetic email, simulated Sheets, OpenAI, Slack",
        "n8n_version": version, "workflow_sha256": hashlib.sha256(body).hexdigest(),
        "cases": results,
    }, indent=2))


if __name__ == "__main__":
    main()
