"""Exercise the exported n8n lead path through approval using loopback services."""

import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
from threading import Thread

from rehearse_uptime import run_n8n


CHAIN = {
    "Lead Webhook (HTTP)": ["Validate Required Fields"],
    "Validate Required Fields": ["Duplicate Lead Check (Odoo)", "Invalid Lead - Missing Fields"],
    "Duplicate Lead Check (Odoo)": ["Duplicate Found?"],
    "Duplicate Found?": ["Update Existing Lead in Odoo", "Create New Lead in Odoo"],
    "Update Existing Lead in Odoo": ["AI Classification (OpenAI / GPT)"],
    "Create New Lead in Odoo": ["AI Classification (OpenAI / GPT)"],
    "AI Classification (OpenAI / GPT)": ["Validate AI Classification"],
    "Validate AI Classification": ["Assess Classification Writeback"],
    "Assess Classification Writeback": ["Classification Cleared for Writeback?"],
    "Classification Cleared for Writeback?": ["Save AI Data to Odoo Lead", "Hold Classification for Review"],
    "Save AI Data to Odoo Lead": ["AI Draft Response (OpenAI / GPT)"],
    "AI Draft Response (OpenAI / GPT)": ["Validate AI Draft"],
    "Validate AI Draft": ["Format Email (HTML/Text)"],
    "Format Email (HTML/Text)": ["Format WhatsApp Template"],
    "Format WhatsApp Template": ["Human Approval (Sales Manager)"],
    "Human Approval (Sales Manager)": ["Approved?"],
    "Approved?": ["Send Brevo Email (Approved Template)", "Return to Sales Team for Review"],
    "Send Brevo Email (Approved Template)": ["Send WhatsApp (Approved Template)"],
    "Send WhatsApp (Approved Template)": ["Update Odoo CRM Lead Status"],
}
LEAD = {"name": "Synthetic Enquiry", "email": "lead@example.invalid", "phone": "+15550101000",
        "message": "Synthetic enquiry with an AED 1,000,000 budget.", "area": "Test neighbourhood", "budget": 1000000}


def output(**fields):
    return {"output": [{"content": [{"text": json.dumps(fields)}]}]}


@contextmanager
def fixture(state):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                result = self.reply(body)
            except (AssertionError, KeyError):
                self.send_error(422)
                return
            state["calls"].append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

        def reply(self, body):
            match self.path:
                case "/lookup":
                    assert body["email"] == LEAD["email"]
                    return state["lead"] or {}
                case "/create":
                    assert not state["lead"] and body["email_from"] == LEAD["email"]
                    state["lead"] = {"id": 42, "email": body["email_from"]}
                    return state["lead"]
                case "/update" | "/save-classification" | "/contacted":
                    assert int(body["id"]) == state["lead"]["id"]
                    if self.path == "/save-classification":
                        assert '"priority": "normal"' in body["description"]
                    if self.path == "/contacted":
                        assert "Status: Contacted" in body["description"]
                    return state["lead"]
                case "/classify":
                    return output(lead_type="purchase", budget=state["classified_budget"], investment_interest=False,
                                  priority="normal", area_preference=LEAD["area"], sentiment="neutral",
                                  recommended_sales_team="fixture-team")
                case "/draft":
                    prefix, separator, enquiry = body["prompt"].rpartition("\nOriginal enquiry (JSON string): ")
                    assert prefix and separator and json.loads(enquiry) == state["expected_enquiry"]
                    return output(email_reply="Synthetic email", whatsapp_reply="Synthetic WhatsApp")
                case "/approval":
                    return {"data": {"approved": state["approval"]}}
                case "/email":
                    assert body["recipient"] == LEAD["email"]
                    assert "Synthetic email" in body["html"] and "Test neighbourhood" in body["subject"]
                    return {"accepted": True}
                case "/whatsapp":
                    assert body["recipient"] == LEAD["phone"] and body["text"] == "Synthetic WhatsApp"
                    return {"accepted": True}
                case "/review":
                    return {"recorded": True}
            raise AssertionError("Unknown local fixture route")

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def make_workflow(source, origin, lead):
    exported = json.loads(source)
    nodes = {node["name"]: node for node in exported["nodes"]}
    for start, targets in CHAIN.items():
        # Portal messaging between draft and approval is outside the tested slice.
        if start == "Format WhatsApp Template":
            continue
        branches = exported["connections"][start]["main"]
        if [branch[0]["node"] for branch in branches] != targets:
            raise RuntimeError(f"Exported routing changed after {start}.")

    def replace_http(name, route, fields=None):
        node = nodes[name]
        node.pop("credentials", None)
        node.update(type="n8n-nodes-base.httpRequest", typeVersion=4.5, parameters={
            "method": "POST", "url": origin + route, "sendBody": True, "specifyBody": "json",
            "jsonBody": "={{ {} }}", "options": {"timeout": 3000},
        })
        if fields:
            node["parameters"].pop("jsonBody")
            node["parameters"].pop("specifyBody")
            node["parameters"]["bodyParameters"] = {"parameters": [
                {"name": key, "value": value} for key, value in fields.items()
            ]}

    lookup = nodes["Duplicate Lead Check (Odoo)"]["parameters"]["filters"]["filter"][0]["value"]
    replace_http("Duplicate Lead Check (Odoo)", "/lookup", {"email": lookup})
    for name, route in (
        ("Create New Lead in Odoo", "/create"), ("Update Existing Lead in Odoo", "/update"),
        ("Save AI Data to Odoo Lead", "/save-classification"), ("Update Odoo CRM Lead Status", "/contacted"),
    ):
        params = nodes[name]["parameters"]
        fields = dict(params["fieldsToSend"]["value"])
        if "opportunityId" in params:
            fields["id"] = params["opportunityId"]["value"]
        replace_http(name, route, fields)

    email = nodes["Send Brevo Email (Approved Template)"]["parameters"]
    replace_http("Send Brevo Email (Approved Template)", "/email",
                 {"recipient": email["receipients"], "subject": email["subject"], "html": email["htmlContent"]})
    wa = nodes["Send WhatsApp (Approved Template)"]["parameters"]
    replace_http("Send WhatsApp (Approved Template)", "/whatsapp",
                 {"recipient": wa["recipientPhoneNumber"], "text": wa["textBody"]})
    draft_node = "AI Draft Response (OpenAI / GPT)"
    draft_prompt = nodes[draft_node]["parameters"]["responses"]["values"][1]["content"]
    replace_http(draft_node, "/draft", {"prompt": draft_prompt})
    for name, route in (
        ("AI Classification (OpenAI / GPT)", "/classify"),
        ("Human Approval (Sales Manager)", "/approval"), ("Return to Sales Team for Review", "/review"),
    ):
        replace_http(name, route)

    entry = nodes["Lead Webhook (HTTP)"]
    entry.update(type="n8n-nodes-base.set", typeVersion=3.4, parameters={
        "mode": "raw", "jsonOutput": json.dumps({"body": lead}), "options": {},
    })
    chosen = set(CHAIN) | {target for row in CHAIN.values() for target in row}
    kept = [nodes[name] for name in sorted(chosen)]
    kept.append({"id": "09bcea05-d0ea-4197-bb07-da119e572734", "name": "Start fixture",
                 "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [-600, 0], "parameters": {}})
    for node in kept:
        if node.get("credentials") or node["type"] not in {
            "n8n-nodes-base.if", "n8n-nodes-base.set", "n8n-nodes-base.noOp", "n8n-nodes-base.code",
            "n8n-nodes-base.httpRequest", "n8n-nodes-base.manualTrigger", "n8n-nodes-base.stopAndError",
        }:
            raise RuntimeError(f"Unexpected fixture node: {node['name']}")
        if node["type"] == "n8n-nodes-base.httpRequest" and not node["parameters"]["url"].startswith(origin + "/"):
            raise RuntimeError("Expected a loopback service boundary.")
    routing = {"Start fixture": ["Lead Webhook (HTTP)"], **CHAIN}
    connections = {name: {"main": [[{"node": target, "type": "main", "index": 0}] for target in targets]}
                   for name, targets in routing.items()}
    return {"name": "Local lead approval fixture", "active": False, "nodes": kept,
            "connections": connections, "settings": {"executionOrder": "v1"}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n8n", default="n8n")
    p.add_argument("--workflow", type=Path,
                   default=Path("workflows/01-ai-real-estate-lead-management/workflow.json"))
    args = p.parse_args()
    exe = shutil.which(args.n8n)
    if not exe:
        p.error("Install n8n or provide its executable with --n8n.")
    source = args.workflow.read_bytes()
    state = {"lead": None, "calls": [], "approval": None}
    observations = []
    with tempfile.TemporaryDirectory(prefix="n8n-approval-") as directory, fixture(state) as origin:
        env = {**os.environ, "N8N_USER_FOLDER": directory, "N8N_DIAGNOSTICS_ENABLED": "false",
               "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
               "N8N_LOG_LEVEL": "info", "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        case_file = Path(directory) / "workflow.json"
        cases = [
            ("new-approved", LEAD, True, "/create", ["/email", "/whatsapp", "/contacted"], LEAD["budget"], None),
            ("replay-denied", {**LEAD, "message": 'أرغب في شقة "مارينا"\nهل يمكنكم المساعدة؟'},
             False, "/update", ["/review"], None, None),
            ("replay-string-approval", {key: value for key, value in LEAD.items() if key != "message"},
             "true", "/update", ["/review"], None, None),
            ("missing-email", {**LEAD, "email": ""}, True, None, [], None, None),
            ("unconfirmed-currency", {**LEAD, "message": "My budget is 650,000 and I have not confirmed the currency."},
             True, "/update", [], 650000, "budget_currency_unconfirmed"),
            ("conflicting-intent", {**LEAD, "message": "أرغب في شراء شقة في دبي وتأجيرها للاستثمار. الميزانية مليون درهم."},
             True, "/update", [], LEAD["budget"], "buyer_intent_conflict"),
            ("unrelated-aed-fee", {**LEAD, "message": "My purchase budget is 650,000. The application fee is AED 500."},
             True, "/update", [], 650000, "budget_amount_unverified"),
            ("different-aed-amount", {**LEAD, "message": "سقف الشراء ٧٥٠ ألف درهم."},
             True, "/update", [], 800000, "budget_amount_unverified"),
            ("arabic-compound-budget-matches", {**LEAD, "message": "سقف الشراء مليون وسبعمئة وخمسون ألف درهم."},
             False, "/update", ["/review"], 1750000, None),
            ("arabic-compound-tail-only", {**LEAD, "message": "سقف الشراء مليون وسبعمئة وخمسون ألف درهم."},
             True, "/update", [], 750000, "budget_amount_unverified"),
        ]
        for name, lead, approval, write, terminal, classified_budget, hold_reason in cases:
            state["approval"] = approval
            state["classified_budget"] = classified_budget
            state["expected_enquiry"] = lead.get("message", "")
            before = len(state["calls"])
            workflow = make_workflow(source, origin, lead)
            workflow["id"] = f"lead-approval-{name}"
            case_file.write_text(json.dumps([workflow]))
            run_n8n(exe, env, "import:workflow", f"--input={case_file}")
            try:
                run_n8n(exe, env, "execute", f"--id={workflow['id']}", "--rawOutput")
            except RuntimeError as error:
                if not hold_reason or f"Classification review required: {hold_reason}" not in str(error):
                    raise
            else:
                if hold_reason:
                    raise RuntimeError(f"{name} should require classification review")
            observed = state["calls"][before:]
            expected = [] if write is None else ["/lookup", write, "/classify"]
            if write is not None and hold_reason is None:
                expected.extend(["/save-classification", "/draft", "/approval", *terminal])
            if observed != expected:
                raise RuntimeError(f"{name} expected {expected}, observed {observed}")
            observations.append({
                "scenario": name, "fixture_calls": observed, "draft_context_verified": "/draft" in observed,
                **({"classification_review_reason": hold_reason} if hold_reason else {}),
            })
    counts = Counter(state["calls"])
    if counts["/create"] != 1 or counts["/email"] != 1 or counts["/whatsapp"] != 1:
        raise RuntimeError("Expected one lead and one approved delivery on each channel.")
    print(json.dumps({
        "n8n_version": version, "source_sha256": hashlib.sha256(source).hexdigest(),
        "scope": "local n8n with mock CRM, model, approval, and delivery services",
        "cases": observations, "totals": dict(counts),
    }, indent=2))


if __name__ == "__main__":
    main()
