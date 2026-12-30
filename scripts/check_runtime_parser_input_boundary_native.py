"""Run the exact published input-boundary reducer in isolated n8n."""
import copy,hashlib,json,subprocess,tempfile,sys
from pathlib import Path
from check_runtime_retry_recovery_native import cli, IMAGE, exact
from check_reliability_runtime import assert_safe, read_result, round_trip_config

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-parser-input-boundary"
TERMINAL="Evaluate plain text boundary"
SELECTED=["english","arabic","chinese","russian","multiple_sources","exact_byte_limit","utf8_byte_limit",
          "exact_batch_byte_limit","max_item_count","too_many_items","binary_attachment","missing_field",
          "unknown_field","fixture_required","source_unknown","html_type","bad_id","duplicate_ids",
          "unicode_byte_limit","batch_size","html","xml","entity","percent_encoded","url","path",
          "bidi","zero_width","atomic_reject"]
LOCAL_JS=r"""
const fs=require('node:fs');
const dir=process.argv[1];
const w=JSON.parse(fs.readFileSync(dir+'/workflow.json','utf8'));
const cases=JSON.parse(fs.readFileSync(dir+'/cases.json','utf8'));
const run=new Function('$input',w.nodes[2].parameters.jsCode);
console.log(JSON.stringify(Object.fromEntries(cases.map(c=>[c.name,run({all:()=>structuredClone(c.items)})[0].json]))));
"""
def main():
    raw=(DIR/"workflow.json").read_bytes();source=json.loads(raw)
    cases_raw=(DIR/"cases.json").read_bytes();all_cases=json.loads(cases_raw)
    lookup={x["name"]:x for x in all_cases}
    assert len(lookup)==len(all_cases)==47 and len(SELECTED)==len(set(SELECTED))==29
    assert_safe(source)
    assert source["nodes"][1]["parameters"]["jsCode"]=="return [{json:"+json.dumps(lookup["english"]["items"][0]["json"],separators=(",",":"))+"}];"
    local=json.loads(subprocess.run(["node","-e",LOCAL_JS,str(DIR)],check=True,capture_output=True,text=True,timeout=30).stdout)
    rows=[];assertions=0
    with tempfile.TemporaryDirectory(prefix="native-parser-boundary-") as d:
        folder=Path(d);imports=folder/"imports";imports.mkdir()
        version=cli(folder,"--version").strip().splitlines()[-1];assert version=="3.7.7"
        prepared={}
        for i,name in enumerate(SELECTED):
            case=lookup[name];w=copy.deepcopy(source)
            if i:
                w["name"]="Parser boundary native "+name;w["id"]="ParserBound"+str(i+1).zfill(5)
                inputs=copy.deepcopy(case["items"])
                if name=="binary_attachment":
                    # Transport-valid fictional base64 bytes so n8n can deliver binary metadata.
                    # The expected boundary output is identical to the local binary rejection.
                    inputs[0]["binary"]["data"].update({"data":"ZmljdGlvbmFs","mimeType":"text/plain"})
                w["nodes"][1]["parameters"]["jsCode"]="return "+json.dumps(inputs,ensure_ascii=True,separators=(",",":"))+";"
            assert_safe(w)
            assert w["nodes"][2]==source["nodes"][2]
            (imports/f"fixture-{i:02}.json").write_text(json.dumps(w))
            prepared[w["name"]]=(case,w)
        cli(folder,"import:workflow","--separate","--input=/data/imports")
        cli(folder,"export:workflow","--all","--output=/data/exported.json")
        actual={w["name"]:w for w in json.loads((folder/"exported.json").read_text())}
        assert set(actual)==set(prepared)
        for name,(c,w) in prepared.items():
            out=actual[name];assert_safe(out)
            assert round_trip_config(out)==round_trip_config(w) and out["connections"]==w["connections"]
            assert out["id"]==w["id"]
        rows.append({"case":"inactive_import_roundtrip","status":"passed","workflows":len(actual)})
        for name,(case,w) in prepared.items():
            print("Native fixture:",case["name"],file=sys.stderr,flush=True)
            result=read_result(cli(folder,"execute","--id="+actual[name]["id"],"--rawOutput"))
            assert result and not result.get("error") and result["lastNodeExecuted"]==TERMINAL
            assert set(result["runData"])=={n["name"] for n in w["nodes"]}
            items=result["runData"][TERMINAL][-1]["data"]["main"][0]
            assert len(items)==1
            report=items[0]["json"]
            for k,v in case["expected"].items():
                assert exact(report[k],v),(case["name"],k)
                assertions+=1
            assert exact(report,local[case["name"]]),(case["name"],"full terminal output mismatch")
            assert report["productionValidated"] is False
            assert report["parserDispatchEnabled"] is False
            assert type(report["externalEffects"]) is int and report["externalEffects"]==0
            assert "CANARY_PRIVATE_STRING" not in json.dumps(report)
            assert "binary" not in items[0]
            if report["status"]=="rejected":assert report["accepted"]==[]
            else:assert len(report["accepted"])==case["expected"]["acceptedCount"]
            assertions+=7
            rows.append({"case":case["name"],"status":"passed","terminal_status":report["status"],
                        "exact_local_output_match":True,"assertions":len(case["expected"])+7})
    print(json.dumps({"scope":"native isolated plain-text parser boundary fixture rehearsal","image":IMAGE,"version":version,
          "workflow_sha256":hashlib.sha256(raw).hexdigest(),"cases_sha256":hashlib.sha256(cases_raw).hexdigest(),
          "checks_passed":len(rows),"checks_expected":len(SELECTED)+1,"native_executions":len(SELECTED),
          "full_output_matches":len(SELECTED),"terminal_assertions":assertions,
          "accepted_executions":sum(r.get("terminal_status")=="fixture_accepted" for r in rows),
          "rejected_executions":sum(r.get("terminal_status")=="rejected" for r in rows),
          "cases":rows,"unselected_local_cases":[x["name"] for x in all_cases if x["name"] not in SELECTED],
          "binary_fixture_note":"Native seed uses transport-valid fictional base64 data and MIME metadata; terminal expected output unchanged.",
          "production_changes":False,"external_effects":0,"temporary_state_cleaned":not folder.exists(),
          "limitations":"Native selected fixtures only; empty batches, invalid item wrappers and remaining local scenarios not all transportable or rerun. No inbound transport, live parser reachability, credentialed integration, upstream fix, exploitability or production security acceptance."},indent=2))
if __name__=="__main__":main()
