"""Execute a tracked legacy synthetic contract through the exact candidate digest."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import contextlib
import io
import check_reliability_runtime as legacy

IMAGE = "n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
VERSION = "3.7.7"
SUITES = ["atomic_storage","b2b_qualification","coverage_reporting","crawl_coverage","crm_cohort","evidence_lifecycle","organic_opportunity","raw_performance","reply_lifecycle","strict_advisory","transfer_planning"]
ALLOWED_ENV = (
    "DB_TYPE", "N8N_USER_FOLDER", "N8N_DIAGNOSTICS_ENABLED",
    "N8N_VERSION_NOTIFICATIONS_ENABLED", "N8N_TEMPLATES_ENABLED",
    "N8N_LOG_LEVEL", "N8N_RUNNERS_ENABLED", "N8N_RUNNERS_BROKER_PORT",
    "NODE_FUNCTION_ALLOW_BUILTIN", "NODE_FUNCTION_ALLOW_EXTERNAL",
    "N8N_RUNNERS_INSECURE_MODE", "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS",
)

def docker_invoke(env, *args, allow_failure=False):
    folder = Path(env["N8N_USER_FOLDER"]).resolve()
    # Only a fresh rehearsal-created temporary directory is shared.
    assert folder.parent == Path(tempfile.gettempdir()).resolve()
    assert folder.name.startswith("n8n-") and folder.is_dir()
    assert env["DB_TYPE"] == "sqlite"
    assert env["N8N_DIAGNOSTICS_ENABLED"] == "false"
    assert env["N8N_RUNNERS_INSECURE_MODE"] == "false"
    assert not env["NODE_FUNCTION_ALLOW_BUILTIN"] and not env["NODE_FUNCTION_ALLOW_EXTERNAL"]
    cmd = ["docker","run","--rm","--pull","never","--network","none",
           "--cap-drop","ALL","--security-opt","no-new-privileges",
           "--user",f"{os.getuid()}:{os.getgid()}",
           "--mount",f"type=bind,source={folder},target={folder}",
           "-e",f"HOME={folder}","-e","N8N_RUNNERS_MODE=internal"]
    for key in ALLOWED_ENV:
        if key in env:
            cmd.extend(["-e",f"{key}={env[key]}"])
    result = subprocess.run([*cmd,IMAGE,*args],text=True,capture_output=True,timeout=150)
    if result.returncode and not allow_failure:
        raise RuntimeError(result.stderr[-1500:] or result.stdout[-1500:])
    return result

def main():
    suite = sys.argv[1]
    assert suite in SUITES
    path = Path(__file__).with_name(f"check_{suite}_runtime.py")
    original = path.read_bytes()
    source = original.decode()
    # Change exactly the expected version on the version assertion; all workflow fixtures and output assertions remain intact.
    adapted, edits = re.subn(r'(assert version\s*==\s*")2\.50\.6(")', r'\g<1>3.7.7\2', source)
    assert edits == 1
    legacy.invoke = docker_invoke
    # The legacy scripts require shutil.which("n8n"); a failing placeholder prevents accidental host execution.
    with tempfile.TemporaryDirectory(prefix="candidate-bin-") as bin_dir:
        placeholder = Path(bin_dir) / "n8n"
        placeholder.write_text("#!/bin/sh\nexit 99\n")
        placeholder.chmod(0o700)
        os.environ["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
        sys.argv = [str(path)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(compile(adapted, str(path), "exec"), {"__name__":"__main__", "__file__":str(path)})
    result = json.loads(out.getvalue())
    assert result["n8n_version"] == VERSION
    assert result["production_changes"] is False
    assert result.get("provider_requests",result.get("network_requests")) == 0
    assert result["passes"] == len(result["cases"])
    assert all(c["status"]=="passed" for c in result["cases"])
    assert result["assertion_count"] == sum(len(c.get("assertions",{})) for c in result["cases"])
    print(json.dumps({"suite":suite,"image":IMAGE,"network_disabled":True,
        "legacy_script_sha256":hashlib.sha256(original).hexdigest(),
        "only_version_assertion_adapted":True,"native_execution":result},indent=2))

if __name__ == "__main__":
    main()
