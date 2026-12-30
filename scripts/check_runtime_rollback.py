"""Offline SQLite copy-forward and clean restore using two exact official images."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path
from check_raw_report_runtime import ROOT, SOURCE, TERMINAL, prepare, field
from check_reliability_runtime import read_result, assert_safe, round_trip_config

BASE = "n8nio/n8n@sha256:ef1beab04097e3200cc9a595b23ae98aa8922da6b1ee63908482eaae139ab0df"
CANDIDATE = "n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
ENV = dict(HOME="/data", N8N_USER_FOLDER="/data", DB_TYPE="sqlite",
           N8N_DIAGNOSTICS_ENABLED="false", N8N_VERSION_NOTIFICATIONS_ENABLED="false",
           N8N_TEMPLATES_ENABLED="false", N8N_LOG_LEVEL="info", N8N_RUNNERS_ENABLED="true",
           N8N_RUNNERS_MODE="internal", NODE_FUNCTION_ALLOW_BUILTIN="", NODE_FUNCTION_ALLOW_EXTERNAL="",
           N8N_RUNNERS_INSECURE_MODE="false", N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true",
           N8N_COMMUNITY_PACKAGES_ENABLED="false")

def cli(folder, image, *args):
    env = [a for k,v in ENV.items() for a in ("-e", f"{k}={v}")]
    cmd = ["docker","run","--rm","--pull","never","--network","none","--cap-drop","ALL",
           "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
           "--mount",f"type=bind,source={folder},target=/data",*env,image,*args]
    out = subprocess.run(cmd,capture_output=True,text=True,timeout=180)
    if out.returncode:
        raise RuntimeError("native CLI failed: " + args[0])
    return out.stdout

def manifest(folder):
    return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}

def database(folder):
    paths = list(folder.rglob("database.sqlite"))
    assert len(paths) == 1
    with sqlite3.connect(paths[0].as_uri()+"?mode=ro",uri=True) as db:
        assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
    return paths[0]

def verify(folder,image,version,wf,expected):
    assert cli(folder,image,"--version").strip().splitlines()[-1] == version
    cli(folder,image,"export:workflow","--all","--output=/data/roundtrip.json")
    exports = json.loads((folder/"roundtrip.json").read_text())
    assert len(exports)==1
    out = exports[0]
    assert_safe(out)
    assert out["name"] == wf["name"] and round_trip_config(out)==round_trip_config(wf)
    assert out["connections"] == wf["connections"]
    result = read_result(cli(folder,image,"execute","--id="+out["id"],"--rawOutput"))
    assert result and not result.get("error") and result["lastNodeExecuted"]==TERMINAL
    assert set(result["runData"]) == {n["name"] for n in wf["nodes"]}
    report = result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
    for key,value in expected.items(): assert field(report,key)==value
    database(folder)
    return {key:field(report,key) for key in expected}

def main():
    raw = (ROOT/SOURCE).read_bytes()
    _,wf,expected = prepare(json.loads(raw))[0]
    checks=[]
    with tempfile.TemporaryDirectory(prefix="n8n-rollback-") as d:
        root=Path(d); original=root/"original"; original.mkdir()
        imports=original/"imports"; imports.mkdir()
        (imports/"fixture.json").write_text(json.dumps(wf))
        cli(original,BASE,"import:workflow","--separate","--input=/data/imports")
        before=verify(original,BASE,"2.50.6",wf,expected)
        checks.append("baseline_inactive_execution_and_integrity")
        # No containers remain running during copies. Never publish the snapshot or configuration.
        snap=root/"snapshot"; shutil.copytree(original,snap)
        reference=manifest(snap)
        assert reference == manifest(original)
        checks.append("offline_full_state_snapshot")
        candidate=root/"candidate"; shutil.copytree(snap,candidate)
        assert manifest(candidate)==reference
        checks.append("forward_copy_byte_equivalence")
        failed=None
        try:
            forward=verify(candidate,CANDIDATE,"3.7.7",wf,expected)
            assert forward==before
            checks.append("candidate_forward_execution_and_integrity")
        except (AssertionError,RuntimeError,ValueError,KeyError,subprocess.TimeoutExpired) as exc:
            failed=type(exc).__name__
        assert manifest(snap)==reference and manifest(original)==reference
        checks.append("snapshot_and_original_unchanged")
        restored=root/"restored"; shutil.copytree(snap,restored)
        assert manifest(restored)==reference
        checks.append("clean_restore_byte_equivalence")
        after=verify(restored,BASE,"2.50.6",wf,expected)
        assert after==before
        checks.append("restored_baseline_execution_and_integrity")
    print(json.dumps({"scope":"isolated official image SQLite fixture rollback; not restricted image",
          "baseline":BASE,"candidate":CANDIDATE,"workflow_sha256":hashlib.sha256(raw).hexdigest(),
          "checks":checks,"passed":len(checks),"expected":7,"forward_failure_type":failed,
          "terminal_assertions_per_successful_execution":len(expected),
          "terminal_assertions_total":len(expected)*(2 if failed else 3),
          "production_changes":False,"production_acceptance":False,
          "limitations":"No real credentials, PostgreSQL, production recovery time or live integrations tested."},indent=2))
    if failed: raise SystemExit(1)

if __name__=="__main__": main()
