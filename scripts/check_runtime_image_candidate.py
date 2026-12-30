"""Rehearse the exact existing synthetic raw-report contract in a disposable official image."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from hashlib import sha256
from check_raw_report_runtime import ROOT, SOURCE, TERMINAL, prepare, field
from check_reliability_runtime import read_result, assert_safe, round_trip_config

def main():
    image = sys.argv[1]
    assert re.fullmatch(r"(?:docker\.io/)?n8nio/n8n@sha256:[0-9a-f]{64}", image), "immutable official image required"
    raw = (ROOT / SOURCE).read_bytes()
    source = json.loads(raw)
    cases = prepare(source)
    rows = []
    with tempfile.TemporaryDirectory(prefix="n8n-image-fixtures-") as temp:
        work = Path(temp)
        def invoke(*args):
            command = ["docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
                "--mount", f"type=bind,source={work},target=/data", "-e", "HOME=/data",
                "-e", "N8N_USER_FOLDER=/data", "-e", "DB_TYPE=sqlite",
                "-e", "N8N_DIAGNOSTICS_ENABLED=false", "-e", "N8N_VERSION_NOTIFICATIONS_ENABLED=false",
                "-e", "N8N_TEMPLATES_ENABLED=false", "-e", "N8N_LOG_LEVEL=info",
                "-e", "N8N_RUNNERS_ENABLED=true", "-e", "N8N_RUNNERS_MODE=internal",
                "-e", "NODE_FUNCTION_ALLOW_BUILTIN=", "-e", "NODE_FUNCTION_ALLOW_EXTERNAL=",
                "-e", "N8N_RUNNERS_INSECURE_MODE=false", "-e", "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true",
                image, *args]
            result = subprocess.run(command, capture_output=True, text=True, timeout=150)
            if result.returncode:
                raise RuntimeError(f"{args[0]} failed: {result.stderr[-1500:]} {result.stdout[-1500:]}")
            return result.stdout
        version = invoke("--version").strip().splitlines()[-1]
        assert version == "3.7.7", version
        print("Candidate version validated: " + version, file=sys.stderr)
        imports = work / "imports"
        imports.mkdir()
        for i, (_, workflow, _) in enumerate(cases):
            (imports / f"fixture-{i}.json").write_text(json.dumps(workflow))
        invoke("import:workflow", "--separate", "--input=/data/imports")
        invoke("export:workflow", "--all", "--output=/data/roundtrip.json")
        actual = {w["name"]: w for w in json.loads((work / "roundtrip.json").read_text())}
        assert set(actual) == {w["name"] for _, w, _ in cases}
        for name, workflow, expected in cases:
            out = actual[workflow["name"]]
            assert_safe(out)
            assert round_trip_config(workflow) == round_trip_config(out)
            assert workflow["connections"] == out["connections"]
            if name == "baseline":
                rows.append({"case":"inactive_original_round_trip","status":"passed","inactive":True})
            result = read_result(invoke("execute", f"--id={out['id']}", "--rawOutput"))
            assert result and not result.get("error"), name
            assert result.get("lastNodeExecuted") == TERMINAL
            assert set(result["runData"]) == {n["name"] for n in workflow["nodes"]}
            report = result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            observed = {}
            for key, value in expected.items():
                got = field(report, key)
                assert got == value, (name, key, got, value)
                observed[key] = got
            rows.append({"case":name,"status":"passed","assertions":observed})
    print(json.dumps({"scope":"disposable official image synthetic raw-report contract",
        "image":image,"n8n_version":version,"network_disabled":True,
        "source_sha256":sha256(raw).hexdigest(),"passes":len(rows),
        "assertion_count":sum(len(r.get("assertions",{})) for r in rows),
        "cases":rows,"production_changes":False,"provider_requests":0},indent=2))

if __name__ == "__main__":
    main()
