"""Check public workflow import and export with a disposable n8n database."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


REPOSITORY = Path(__file__).resolve().parents[1]
WORKFLOWS = (
    "examples/dpd-organic-social/week-two-draft-review.json",
    "examples/dpd-organic-social/pinterest-instagram-draft-review.json",
    "examples/dpd-organic-social/linkedin-organic-draft-queue.json",
    "examples/landbot-qa-webhook/workflow.json",
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_n8n(*args, env):
    subprocess.run(["n8n", *args], env=env, check=True, stdout=sys.stderr, timeout=120)


def assert_inactive_and_credential_free(workflow):
    if workflow.get("active") is not False:
        raise ValueError(f"{workflow['name']} must be inactive")
    if any(node.get("credentials") for node in workflow["nodes"]):
        raise ValueError(f"{workflow['name']} contains credentials")


def node_configuration(workflow):
    return {
        node["name"]: (node["type"], node["typeVersion"], node["parameters"])
        for node in workflow["nodes"]
    }


def check_imports():
    expected = {path: read_json(REPOSITORY / path) for path in WORKFLOWS}
    with tempfile.TemporaryDirectory(prefix="n8n-portfolio-import-") as folder:
        workspace = Path(folder)
        imports = workspace / "imports"
        imports.mkdir()
        for path, workflow in expected.items():
            assert_inactive_and_credential_free(workflow)
            shutil.copyfile(REPOSITORY / path, imports / Path(path).name)

        env = {
            **os.environ,
            "DB_TYPE": "sqlite",
            "N8N_USER_FOLDER": str(workspace),
            "N8N_DIAGNOSTICS_ENABLED": "false",
            "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
        }
        exported = workspace / "round-trip.json"
        run_n8n("import:workflow", "--separate", f"--input={imports}", env=env)
        run_n8n("export:workflow", "--all", f"--output={exported}", env=env)
        actual = {workflow["name"]: workflow for workflow in read_json(exported)}

    if set(actual) != {workflow["name"] for workflow in expected.values()}:
        raise ValueError("Exported workflow names differ from the imported set")

    results = []
    for path, source in expected.items():
        exported = actual[source["name"]]
        assert_inactive_and_credential_free(exported)
        if node_configuration(source) != node_configuration(exported):
            raise ValueError(f"Node configuration changed during import: {path}")
        if source["connections"] != exported["connections"]:
            raise ValueError(f"Connections changed during import: {path}")
        results.append({"path": path, "name": source["name"], "status": "passed"})
    return results


if __name__ == "__main__":
    print(json.dumps({"scope": "n8n import and export", "cases": check_imports()}, indent=2))
