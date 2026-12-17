"""Check exported n8n Odoo CRM nodes against a disposable loopback database."""

import argparse
from copy import deepcopy
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlsplit
from uuid import uuid4

from rehearse_lead_approval import LEAD
from rehearse_uptime import run_n8n


ENTRY = "Lead Webhook (HTTP)"
LOOKUP = "Duplicate Lead Check (Odoo)"
CREATE = "Create New Lead in Odoo"
UPDATE = "Update Existing Lead in Odoo"
NODES = {
    ENTRY, "Validate Required Fields", "Invalid Lead - Missing Fields",
    LOOKUP, "Duplicate Found?", CREATE, UPDATE,
}
CREDENTIAL_ID = "local-odoo-rehearsal"
CREDENTIAL_TYPE = "odooApiKeyApi"


def odoo_json(origin, path, body=None, *, db, api_key):
    conn = HTTPConnection(origin.hostname, origin.port, timeout=15)
    try:
        conn.request("GET" if body is None else "POST", path,
                     None if body is None else json.dumps(body),
                     {"Content-Type": "application/json", "X-Odoo-Database": db,
                      "Authorization": f"bearer {api_key}"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Odoo returned HTTP {response.status} for {path}.")
        return json.loads(response.read())
    finally:
        conn.close()


def make_workflow(source, case_id, lead):
    nodes = {node["name"]: deepcopy(node) for node in source["nodes"] if node["name"] in NODES}
    if nodes.keys() != NODES:
        raise ValueError("The exported CRM slice changed.")
    nodes[ENTRY].update(type="n8n-nodes-base.set", typeVersion=3.4, parameters={
        "mode": "raw", "jsonOutput": json.dumps({"body": lead}), "options": {},
    })
    for name in (LOOKUP, CREATE, UPDATE):
        if nodes[name]["type"] != "n8n-nodes-base.odoo":
            raise ValueError(f"Expected the native Odoo node at {name}.")
        if nodes[name]["parameters"].get("authentication", CREDENTIAL_TYPE) != CREDENTIAL_TYPE:
            raise ValueError(f"Expected JSON-2 API key authentication at {name}.")
        nodes[name]["credentials"] = {CREDENTIAL_TYPE: {"id": CREDENTIAL_ID, "name": CREDENTIAL_ID}}
    connections = {
        name: {"main": [[link for link in branch if link["node"] in NODES]
                        for branch in outputs["main"]]}
        for name, outputs in source["connections"].items() if name in NODES
    }
    connections["Start rehearsal"] = {"main": [[{"node": ENTRY, "type": "main", "index": 0}]]}
    nodes["Start rehearsal"] = {
        "id": "60d35b17-0d13-4427-acc6-37077be36e0d", "name": "Start rehearsal",
        "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [-500, 0],
        "parameters": {},
    }
    return {"id": case_id, "name": case_id, "active": False, "nodes": list(nodes.values()),
            "connections": connections, "settings": {"executionOrder": "v1"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n8n", default="n8n")
    parser.add_argument("--workflow", type=Path,
                        default=Path("workflows/01-ai-real-estate-lead-management/workflow.json"))
    parser.add_argument("--odoo-url", default="http://127.0.0.1:8069")
    args = parser.parse_args()
    origin = urlsplit(args.odoo_url)
    if (origin.scheme != "http" or origin.hostname != "127.0.0.1" or not origin.port
            or origin.username or origin.password or origin.path not in ("", "/")
            or origin.query or origin.fragment):
        parser.error("Use a loopback HTTP URL with an explicit port and no credentials or path.")
    db = os.environ.get("ODOO_REHEARSAL_DB")
    api_key = os.environ.get("ODOO_REHEARSAL_API_KEY")
    exe = shutil.which(args.n8n)
    if not all((db, api_key, exe)):
        parser.error("Set the disposable database and API key environment variables and install n8n.")
    version = odoo_json(origin, "/web/version", db=db, api_key=api_key)["version"]
    source_bytes = args.workflow.read_bytes()
    source = json.loads(source_bytes)
    email = f"n8n-{uuid4().hex}@example.invalid"

    def records():
        return odoo_json(origin, "/json/2/crm.lead/search_read", {
            "domain": [["email_from", "=", email]], "fields": ["id", "description"],
        }, db=db, api_key=api_key)

    with tempfile.TemporaryDirectory(prefix="n8n-odoo-") as folder:
        work = Path(folder)
        env = {**os.environ, "N8N_USER_FOLDER": folder, "N8N_DIAGNOSTICS_ENABLED": "false",
               "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        n8n_version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        credential_file = work / "credentials.json"
        credential_file.touch(mode=0o600)
        credential_file.write_text(json.dumps([{
            "id": CREDENTIAL_ID, "name": CREDENTIAL_ID, "type": CREDENTIAL_TYPE,
            "data": {"url": args.odoo_url.rstrip("/"), "db": db, "apiKey": api_key},
        }]))
        try:
            run_n8n(exe, env, "import:credentials", f"--input={credential_file}")
        finally:
            credential_file.unlink()
        workflow_file = work / "workflow.json"
        lead_id = None
        results = []
        for label, message, address in (
            ("missing-email", "Invalid synthetic enquiry", ""),
            ("new-lead", "Initial synthetic enquiry", email),
            ("replay", "Updated synthetic enquiry", email),
        ):
            workflow = make_workflow(source, f"odoo-{label}", {**LEAD, "email": address, "message": message})
            workflow_file.write_text(json.dumps([workflow]))
            run_n8n(exe, env, "import:workflow", f"--input={workflow_file}")
            lines = run_n8n(exe, env, "execute", f"--id={workflow['id']}", "--rawOutput").strip().splitlines()
            result = json.loads("\n".join(lines[lines.index("{"):]))
            run_data = result.get("data", result)["resultData"]["runData"]
            rows = records()
            expected_node = {"missing-email": "Invalid Lead - Missing Fields", "new-lead": CREATE,
                             "replay": UPDATE}[label]
            writes = set(run_data).intersection({CREATE, UPDATE})
            expected_writes = {expected_node} if label != "missing-email" else set()
            if expected_node not in run_data or writes != expected_writes:
                raise RuntimeError(f"Unexpected workflow route for {label}.")
            if label == "missing-email":
                if LOOKUP in run_data or rows:
                    raise RuntimeError("Invalid input reached Odoo.")
            else:
                if len(rows) != 1 or message not in rows[0]["description"]:
                    raise RuntimeError(f"Unexpected Odoo record for {label}.")
                if lead_id is not None and rows[0]["id"] != lead_id:
                    raise RuntimeError("Replay did not update the original Odoo record.")
                lead_id = rows[0]["id"]
            results.append({"case": label, "route": expected_node, "matching_records": len(rows)})
    print(json.dumps({"scope": "native n8n Odoo CRM nodes and disposable loopback Odoo",
                      "n8n_version": n8n_version, "odoo_version": version,
                      "workflow_sha256": hashlib.sha256(source_bytes).hexdigest(),
                      "cases": results, "replay_preserved_record_id": True}, indent=2))


if __name__ == "__main__":
    main()
