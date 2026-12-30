"""Native synthetic monitoring candidate verification using the exact official image."""
import copy
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from check_reliability_runtime import assert_safe, read_result, round_trip_config

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-incident-monitoring"
IMAGE="n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
TERMINAL="Reduce sanitized incident evidence"
ENV=dict(HOME="/data",N8N_USER_FOLDER="/data",DB_TYPE="sqlite",
         N8N_DIAGNOSTICS_ENABLED="false",N8N_VERSION_NOTIFICATIONS_ENABLED="false",
         N8N_TEMPLATES_ENABLED="false",N8N_RUNNERS_ENABLED="true",N8N_RUNNERS_MODE="internal",
         NODE_FUNCTION_ALLOW_BUILTIN="",NODE_FUNCTION_ALLOW_EXTERNAL="",N8N_RUNNERS_INSECURE_MODE="false",
         N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true",N8N_COMMUNITY_PACKAGES_ENABLED="false")

def cli(folder,*args):
    ea=[x for k,v in ENV.items() for x in ("-e",k+"="+v)]
    result=subprocess.run(["docker","run","--rm","--pull","never","--network","none",
                           "--cap-drop","ALL","--security-opt","no-new-privileges",
                           "--user",f"{os.getuid()}:{os.getgid()}",
                           "--mount",f"type=bind,source={folder},target=/data",*ea,IMAGE,*args],
                           capture_output=True,text=True,timeout=180)
    if result.returncode:raise RuntimeError("native CLI failed: "+args[0])
    return result.stdout

def field(obj,path):
    for k in path.split("."):
        obj=(len(obj) if k=="length" else obj[int(k)]) if isinstance(obj,list) else obj[k]
    return obj

def main():
    assert field({"items":[{"status":"ok"}]},"items.length")==1
    assert field({"items":[{"status":"ok"}]},"items.0.status")=="ok"
    raw=(DIR/"workflow.json").read_bytes(); source=json.loads(raw)
    fixtures=[x for x in json.loads((DIR/"cases.json").read_text()) if x["native"]]
    assert len(fixtures)==10 and fixtures[0]["name"]=="baseline"
    assert_safe(source)
    assert source["nodes"][1]["parameters"]["jsCode"]=="return [{json:"+json.dumps(fixtures[0]["input"],separators=(",",":"))+"}];"
    rows=[];assertions=0
    with tempfile.TemporaryDirectory(prefix="native-monitor-") as d:
        folder=Path(d); imports=folder/"imports";imports.mkdir()
        prepared={}
        version=cli(folder,"--version").strip().splitlines()[-1]
        assert version=="3.7.7"
        for i,c in enumerate(fixtures):
            w=copy.deepcopy(source)
            if i:
                w["name"]="Monitoring native "+c["name"]
                w["id"]="MonIncident"+str(i+1).zfill(5)
                w["nodes"][1]["parameters"]["jsCode"]="return [{json:"+json.dumps(c["input"],separators=(",",":"))+"}];"
            assert_safe(w)
            assert w["nodes"][2]==source["nodes"][2]
            prepared[w["name"]]=(c,w)
            (imports/f"fixture-{i}.json").write_text(json.dumps(w))
        cli(folder,"import:workflow","--separate","--input=/data/imports")
        cli(folder,"export:workflow","--all","--output=/data/exported.json")
        exported={w["name"]:w for w in json.loads((folder/"exported.json").read_text())}
        assert set(exported)==set(prepared)
        for name,(case,w) in prepared.items():
            actual=exported[name]
            assert_safe(actual)
            assert round_trip_config(actual)==round_trip_config(w) and actual["connections"]==w["connections"]
        rows.append({"case":"inactive_import_roundtrip","status":"passed"})
        for name,(case,w) in prepared.items():
            result=read_result(cli(folder,"execute","--id="+exported[name]["id"],"--rawOutput"))
            assert result and not result.get("error") and result["lastNodeExecuted"]==TERMINAL
            assert set(result["runData"])=={n["name"] for n in w["nodes"]}
            report=result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            for key,value in case["expected"].items():
                assert field(report,key)==value,(case["name"],key)
                assertions+=1
            assert report["notificationEnabled"] is False and report["productionValidated"] is False
            assert "CANARY_PRIVATE_STRING" not in json.dumps(report)
            assertions+=3
            rows.append({"case":case["name"],"status":"passed","assertions":len(case["expected"])+3})
    print(json.dumps({"scope":"native isolated incident-monitoring fixture only","image":IMAGE,"version":version,
          "workflow_sha256":hashlib.sha256(raw).hexdigest(),"checks_passed":len(rows),"checks_expected":11,
          "terminal_assertions":assertions,"cases":rows,"production_changes":False,"notifications_sent":0},indent=2))

if __name__=="__main__":main()
