"""Rehearse native WhatsApp workflow routing with synthetic events and provider stand-ins."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from rehearse_uptime import run_n8n

EXPORT = Path("workflows/11-whatsapp-customer-service-agent/workflow.json")
BUSINESS = "fixture-business"
SENDER_A, SENDER_B = "15550101001", "15550101002"
MATCHED_ORDER = {
    "message_id": "wamid.fixture.order",
    "sender": SENDER_A,
    "sku": "SKU-1",
    "quantity": 2,
    "status": "pending_review",
}
FAQ_REPLY = "FAQ fixture reply"
ACCEPTED = "was recorded for review"
UNCERTAIN = "could not confirm"
CASES = {
    "two-senders": ([(SENDER_A, "Hello"), (SENDER_B, "Help")], [SENDER_A, SENDER_B], FAQ_REPLY, False),
    "wrong-business": ([(SENDER_A, "ORDER SKU-1 2")], [], "", False),
    "matching-write": ([(SENDER_A, "ORDER SKU-1 2")], [SENDER_A], ACCEPTED, True),
    "replayed-order": ([(SENDER_A, "ORDER SKU-1 2")], [], "", False),
    "different-sender": ([(SENDER_A, "ORDER SKU-1 2")], [SENDER_A], UNCERTAIN, True),
    "different-sku": ([(SENDER_A, "ORDER SKU-1 2")], [SENDER_A], UNCERTAIN, True),
    "different-quantity": ([(SENDER_A, "ORDER SKU-1 2")], [SENDER_A], UNCERTAIN, True),
    "ambiguous-write": ([(SENDER_A, "ORDER SKU-1 2")], [SENDER_A], UNCERTAIN, True),
}


def literal_items(*rows):
    return "return " + json.dumps([{"json": row} for row in rows]) + ";"


def make_fixture(export, case, messages):
    workflow = json.loads(export)
    workflow["active"] = False
    workflow["id"] = f"whatsapp-fixture-{case}"
    connection_map = workflow["connections"]
    nodes = {node["name"]: node for node in workflow["nodes"]}
    model_dependencies = {"Google Gemini Chat Model", "Simple Memory", "Get Inventory", "Get FAQ"}
    workflow["nodes"] = [node for node in workflow["nodes"] if node["name"] not in model_dependencies]
    for name in model_dependencies:
        connection_map.pop(name, None)

    def code_node(name, script):
        nodes[name].update(type="n8n-nodes-base.code", typeVersion=2, parameters={"jsCode": script})

    orders = [dict(MATCHED_ORDER)]
    if case == "different-sender":
        orders[0]["sender"] = SENDER_B
    elif case == "different-sku":
        orders[0]["sku"] = "SKU-2"
    elif case == "different-quantity":
        orders[0]["quantity"] = 3
    elif case == "ambiguous-write":
        orders.append(dict(MATCHED_ORDER))

    event = {
        "metadata": {"phone_number_id": BUSINESS if case != "wrong-business" else "fixture-other"},
        "messages": [
            {
                "id": f"wamid.fixture.{index}" if case == "two-senders" else MATCHED_ORDER["message_id"],
                "from": sender,
                "type": "text",
                "text": {"body": message},
            }
            for index, (sender, message) in enumerate(messages)
        ],
    }
    workflow["nodes"].append({
        "id": "d2bbec5e-9bf7-457c-bb00-8cc52d62178d", "name": "Start fixture",
        "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1,
        "position": [-600, 0], "parameters": {},
    })
    connection_map["Start fixture"] = {"main": [[{"node": "WhatsApp Trigger", "type": "main", "index": 0}]]}
    code_node("WhatsApp Trigger", literal_items(event))
    normalize = nodes["Normalize Incoming Text"]["parameters"]["jsCode"]
    if normalize.count("REPLACE_WITH_PHONENUMBERID_1") != 1:
        raise RuntimeError("The business number placeholder changed")
    nodes["Normalize Incoming Text"]["parameters"]["jsCode"] = normalize.replace(
        "REPLACE_WITH_PHONENUMBERID_1", BUSINESS,
    )
    code_node("Find Recorded Order", literal_items(MATCHED_ORDER if case == "replayed-order" else {}))
    code_node("Check Requested SKU", literal_items({"sku": "SKU-1", "available_quantity": 5}))
    code_node("Post Orders", literal_items(*orders))
    code_node("AI Agent", "return $input.all().map(({json}) => ({json:{output:'FAQ fixture reply', sessionKey:json.sessionKey}}));")
    code_node("Send message", "return $input.all();")
    allowed_types = {
        "n8n-nodes-base.manualTrigger", "n8n-nodes-base.code",
        "n8n-nodes-base.splitInBatches", "n8n-nodes-base.if",
    }
    for node in workflow["nodes"]:
        node.pop("credentials", None)
        if node["type"] not in allowed_types:
            raise RuntimeError(f"Unexpected node in provider fixture: {node['name']}")
    return workflow


def collect(run, name):
    return [
        item["json"]
        for execution in run.get(name, [])
        for output in execution.get("data", {}).get("main", [])
        for item in output or []
    ]


def main():
    exe = shutil.which("n8n")
    if not exe:
        raise SystemExit("Install n8n 2.50.6 on PATH.")
    exported = EXPORT.read_bytes()
    results = []
    with tempfile.TemporaryDirectory(prefix="n8n-wa-receipt-") as folder:
        env = {
            **os.environ, "N8N_USER_FOLDER": folder, "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
            "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true",
        }
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        workflows = [make_fixture(exported, case, values[0]) for case, values in CASES.items()]
        path = Path(folder) / "fixtures.json"
        path.write_text(json.dumps(workflows))
        run_n8n(exe, env, "import:workflow", f"--input={path}")
        for (case, (_, recipients, expected_text, wrote)), workflow in zip(CASES.items(), workflows, strict=True):
            lines = run_n8n(exe, env, "execute", f"--id={workflow['id']}", "--rawOutput").strip().splitlines()
            result = json.loads("\n".join(lines[lines.index("{"):]))
            data = result.get("data", result)["resultData"]
            run = data["runData"]
            replies = collect(run, "Send message")
            faq_keys = [item["sessionKey"] for item in collect(run, "AI Agent")]
            expected_keys = [f"{BUSINESS}:{sender}" for sender in recipients] if case == "two-senders" else []
            if (
                data.get("error") or [item["recipient"] for item in replies] != recipients
                or any(expected_text not in item["text"] for item in replies)
                or faq_keys != expected_keys or ("Post Orders" in run) != wrote
            ):
                raise RuntimeError(f"Unexpected response for {case}: {replies}, keys={faq_keys}, nodes={list(run)}")
            results.append({
                "case": case, "reply_count": len(replies), "simulated_write_reached": wrote,
                "sender_keys_matched": True,
            })
    print(json.dumps({
        "scope": "Native n8n routing and Code nodes with synthetic messages and simulated Gemini, Sheets, WhatsApp",
        "n8n_version": version, "workflow_sha256": hashlib.sha256(exported).hexdigest(),
        "cases": results,
    }, indent=2))


if __name__ == "__main__":
    main()
