"""Native synthetic retry recovery candidate verification using the exact official image."""
import copy
import hashlib
import json
import os
import subprocess
import tempfile
import re
import sys
from pathlib import Path
from check_reliability_runtime import assert_safe, read_result, round_trip_config

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-retry-recovery"
IMAGE="n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
TERMINAL="Evaluate recovery policy"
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
    if result.returncode:
        # Fixture-only diagnostics: report only error text, never full CLI output or state.
        def scrub(value):
            value=str(value).replace("CANARY_PRIVATE_STRING","[redacted]")
            if re.search(r"password|credential|secret|encryption|token|private.key",value,re.I):return "[sensitive diagnostic omitted]"
            return re.sub(r"[a-f0-9]{24,}","[redacted]",value)[:350]
        print("Native CLI exit:",result.returncode,args[0],file=sys.stderr)
        try:
            data=read_result(result.stdout)
            if data and data.get("error"):
                err=data["error"]
                print("Native execution error:",scrub(err.get("message","")),file=sys.stderr)
        except (ValueError,KeyError,TypeError,AttributeError):pass
        for line in (result.stderr+"\n"+result.stdout).splitlines():
            if len(line)<500 and re.search(r"error|failed|exception|timeout|denied",line,re.I):
                print("Native diagnostic:",scrub(line),file=sys.stderr)
        raise RuntimeError("native CLI failed: "+args[0])
    return result.stdout

def field(obj,path):
    for k in path.split("."):
        obj=(len(obj) if k=="length" else obj[int(k)]) if isinstance(obj,list) else obj[k]
    return obj

SELECTED=["exhaustion to dead letter","successful first attempt","retry not yet due","retry eligible exactly at deadline","rate limit longer than backoff","ambiguous non-idempotent review","idempotent ambiguous retry","explicit expiration retry","non-idempotent expired lease review","recovery preserves identity","reconciled applied without resend","duplicate event no extra attempt","privacy fields stripped","multiple jobs reconciled","event ID conflict","early retry","late acknowledgement from old lease","ambiguous recovery unsafe","recovery limit"]
# Full-output parity is additional to independently specified fixture expectations.
LOCAL_JS = r"""
const fs=require("node:fs");
const dir=process.argv[1];
const source=JSON.parse(fs.readFileSync(dir+"/workflow.json","utf8"));
const cases=JSON.parse(fs.readFileSync(dir+"/cases.json","utf8"));
const run=new Function("$input",source.nodes[2].parameters.jsCode);
console.log(JSON.stringify(Object.fromEntries(cases.map(c=>[c.name,run({first:()=>({json:c.input})})[0].json]))));
"""
def exact(a,b):
    return json.dumps(a,sort_keys=True,separators=(",",":"))==json.dumps(b,sort_keys=True,separators=(",",":"))
def main():
    raw=(DIR/"workflow.json").read_bytes();source=json.loads(raw)
    cases_raw=(DIR/"cases.json").read_bytes()
    all_cases=json.loads(cases_raw)
    lookup={c["name"]:c for c in all_cases}
    assert len(lookup)==len(all_cases)==54 and len(SELECTED)==len(set(SELECTED))==19
    fixtures=[lookup[name] for name in SELECTED]
    local=json.loads(subprocess.run(["node","-e",LOCAL_JS,str(DIR)],check=True,capture_output=True,text=True,timeout=30).stdout)
    assert set(local)==set(lookup)
    assert_safe(source)
    assert source["nodes"][1]["parameters"]["jsCode"]=="return [{json:"+json.dumps(fixtures[0]["input"],separators=(",",":"))+"}];"
    rows=[];assertions=0
    with tempfile.TemporaryDirectory(prefix="native-retry-") as d:
        folder=Path(d);imports=folder/"imports";imports.mkdir()
        prepared={}
        version=cli(folder,"--version").strip().splitlines()[-1]
        assert version=="3.7.7"
        for i,c in enumerate(fixtures):
            w=copy.deepcopy(source)
            if i:
                w["name"]="Retry recovery native "+c["name"]
                w["id"]="RetryRecover"+str(i+1).zfill(4)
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
        rows.append({"case":"inactive_import_roundtrip","status":"passed","workflows":len(exported)})
        for name,(case,w) in prepared.items():
            print("Running fixture:",case["name"],file=sys.stderr,flush=True)
            result=read_result(cli(folder,"execute","--id="+exported[name]["id"],"--rawOutput"))
            assert result and not result.get("error") and result["lastNodeExecuted"]==TERMINAL
            assert set(result["runData"])=={n["name"] for n in w["nodes"]}
            outputs=result["runData"][TERMINAL][-1]["data"]["main"][0]
            assert len(outputs)==1
            report=outputs[0]["json"]
            for key,value in case["expected"].items():
                assert exact(field(report,key),value),(case["name"],key)
                assertions+=1
            assert exact(report,local[case["name"]]),(case["name"],"full terminal output parity")
            assert report["dispatchEnabled"] is False
            assert report["productionValidated"] is False
            assert type(report["externalEffects"]) is int and report["externalEffects"]==0
            assert "CANARY_PRIVATE_STRING" not in json.dumps(report)
            assertions+=5
            rows.append({"case":case["name"],"status":"passed","terminal_status":report["status"],"exact_local_output_match":True,"assertions":len(case["expected"])+5})
    print(json.dumps({"scope":"native isolated centralized retry recovery fixture only","image":IMAGE,"version":version,
          "workflow_sha256":hashlib.sha256(raw).hexdigest(),"cases_sha256":hashlib.sha256(cases_raw).hexdigest(),
          "checks_passed":len(rows),"checks_expected":len(SELECTED)+1,"native_executions":len(SELECTED),
          "full_output_matches":len(SELECTED),"terminal_assertions":assertions,"cases":rows,"production_changes":False,"external_effects":0,
          "temporary_state_cleaned":not folder.exists(),"limitations":"No real Error Trigger, queue persistence, concurrent claims, provider actions, authenticated approvals or production acceptance."},indent=2))

if __name__=="__main__":main()
