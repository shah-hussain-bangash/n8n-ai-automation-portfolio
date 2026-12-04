"""Verify the exported real estate workflow's intake boundary in n8n."""

import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

from rehearse_uptime import run_n8n


def make_workflow(source, workflow_id, body):
    exported = json.loads(source)
    names = ["Lead Webhook (HTTP)", "Validate Required Fields",
             "Duplicate Lead Check (Odoo)", "Invalid Lead - Missing Fields"]
    selected = {node["name"]: node for node in exported["nodes"] if node["name"] in names}
    for name in names:
        if name not in selected:
            raise RuntimeError(f"Source workflow no longer contains {name}.")
    selected[names[0]].update(type="n8n-nodes-base.manualTrigger", typeVersion=1, parameters={})
    selected[names[2]].update(type="n8n-nodes-base.noOp", typeVersion=1, parameters={})
    selected[names[2]].pop("credentials", None)
    connections = {name: exported["connections"][name] for name in names[:2]}
    connections[names[0]] = {"main": [[{"node": "Synthetic lead", "type": "main", "index": 0}]]}
    connections["Synthetic lead"] = exported["connections"][names[0]]
    return {
        "id": workflow_id, "name": f"Lead intake fixture {workflow_id}", "active": False,
        "settings": {"executionOrder": "v1"}, "connections": connections,
        "nodes": list(selected.values()) + [{
            "id": "02bd906e-6a63-4c04-a73f-c6c542b3c14c", "name": "Synthetic lead",
            "type": "n8n-nodes-base.set", "typeVersion": 3.4, "position": [140, 0],
            "parameters": {"mode": "raw", "jsonOutput": json.dumps({"body": body}), "options": {}},
        }],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n8n", default="n8n")
    parser.add_argument("--workflow", type=Path,
                        default=Path("workflows/01-ai-real-estate-lead-management/workflow.json"))
    args = parser.parse_args()
    exe = shutil.which(args.n8n)
    if not exe:
        parser.error("Install n8n first or pass its executable with --n8n.")
    source = args.workflow.read_bytes()
    cases = {
        "complete": {"name": "Sample Lead", "email": "sample@example.invalid"},
        "missing-email": {"name": "Sample Lead", "email": ""},
        "missing-name": {"name": "", "email": "sample@example.invalid"},
    }
    observations = []
    with tempfile.TemporaryDirectory(prefix="n8n-lead-") as directory:
        env = {**os.environ, "N8N_USER_FOLDER": directory, "N8N_DIAGNOSTICS_ENABLED": "false",
               "N8N_VERSION_NOTIFICATIONS_ENABLED": "false", "N8N_TEMPLATES_ENABLED": "false",
               "N8N_LOG_LEVEL": "info", "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = run_n8n(exe, env, "--version").strip().splitlines()[-1]
        case_file = Path(directory) / "workflow.json"
        for name, body in cases.items():
            identifier = f"lead-{name}"
            case_file.write_text(json.dumps([make_workflow(source, identifier, body)]))
            run_n8n(exe, env, "import:workflow", f"--input={case_file}")
            output = run_n8n(exe, env, "execute", f"--id={identifier}", "--rawOutput")
            lines = output.strip().splitlines()
            result = json.loads("\n".join(lines[lines.index("{"):]))
            nodes = result["data"]["resultData"]["runData"]
            handed_off = "Duplicate Lead Check (Odoo)" in nodes
            rejected = "Invalid Lead - Missing Fields" in nodes
            if "Validate Required Fields" not in nodes or (handed_off, rejected) != (
                name == "complete", name != "complete",
            ):
                raise RuntimeError(f"Unexpected routing for {name}: {list(nodes)}")
            observations.append({"scenario": name, "rejected": rejected, "reached_crm_boundary": handed_off})

    print(json.dumps({
        "n8n_version": version, "source_sha256": hashlib.sha256(source).hexdigest(),
        "environment": "local n8n with synthetic enquiries",
        "scope": "required-field validation and routing to a no-op stand-in for the CRM boundary",
        "observations": observations,
    }, indent=2))


if __name__ == "__main__":
    main()
