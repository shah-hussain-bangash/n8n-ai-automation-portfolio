"""Native isolated n8n qualification candidate rehearsal; entirely fictional inputs."""
import copy
import json
import os
import shutil
import socket
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke, read_result, assert_safe, round_trip_config

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/organization-criteria-matching/qualification-candidate/workflow.json"
TERMINAL = "Match and qualify fictional organizations"
SEED = "Seed fictional organization batch"

def row(domain="a.invalid", **overrides):
    return {"domain":domain,"category":"fixture-agency","region":"fixture-dubai",
            "approvedForReview":True,"sourceStatus":"available","need":"confirmed",
            "timing":"near_term","budget":"aligned","evidenceId":"fixture-evidence-1",**overrides}

def batch(rows, **overrides):
    return {"scope":"synthetic_offline_only","batchId":"fixture-batch-1",
            "criteria":{"categories":["fixture-agency"],"regions":["fixture-dubai"],"limit":10},
            "organizations":rows,"existingDomains":[],"suppressedDomains":[],**overrides}

def field(report, key):
    for part in key.split("."):
        report = report[int(part)] if isinstance(report,list) else report[part]
    return report

def edge(node):
    return {"main":[[{"node":node,"type":"main","index":0}]]}

def prepare(source):
    assert_safe(source)
    trigger, terminal = source["nodes"]
    assert trigger["type"] == "n8n-nodes-base.manualTrigger"
    assert terminal["type"] == "n8n-nodes-base.code" and terminal["name"] == TERMINAL
    assert source["connections"] == {trigger["name"]:edge(TERMINAL)}
    original=copy.deepcopy(source)
    original["id"]="B2BQualNative0000"
    common={"scope":"synthetic_offline_only","policy":"fixture-v1","reviewRequired":True,
            "contactExtractionEnabled":False,"outreachEnabled":False,"writeEnabled":False}
    cases=[]
    def add(name, payload, expected, reject=None):
        w=copy.deepcopy(source)
        w["id"]="B2BQualNative"+str(len(cases)+1).zfill(4)
        w["name"]="B2B qualification synthetic "+name
        seed={"name":SEED,"id":"373a9fe7-bd04-4bee-90aa-000000000403",
              "type":"n8n-nodes-base.code","typeVersion":2,"position":[120,0],
              "parameters":{"jsCode":"return [{json:"+json.dumps(payload)+"}];"}}
        w["nodes"].insert(1, seed)
        w["connections"]={trigger["name"]:edge(SEED),SEED:edge(TERMINAL)}
        assert w["nodes"][-1] == terminal
        assert_safe(w)
        cases.append((name,w,{**common,**expected} if reject is None else {},reject))
    add("baseline",batch([row()]),{"counts.qualified":1,"counts.selected":1,"selected.0.organizationKey":"a.invalid",
        "selected.0.qualificationScore":100,"selected.0.priority":"high","selected.0.reviewRequired":True})
    add("ranking_and_limit",batch([row("z.invalid"),row("a.invalid"),row("b.invalid",need="possible")],
        criteria={"categories":["fixture-agency"],"regions":["fixture-dubai"],"limit":2}),
        {"counts.qualified":3,"counts.deferred":1,"counts.selected":2,"selected.0.organizationKey":"a.invalid","selected.1.organizationKey":"z.invalid"})
    add("standard_scores",batch([row("b.invalid",need="possible"),row("c.invalid",timing="later")]),
        {"counts.selected":2,"selected.0.organizationKey":"c.invalid","selected.0.qualificationScore":80,
         "selected.1.qualificationScore":75,"selected.1.priority":"standard"})
    add("suppression_priority",batch([row(),row(budget="unknown")],existingDomains=["a.invalid"],suppressedDomains=[" WWW.A.INVALID. "]),
        {"counts.suppressed":1,"counts.existing":0,"counts.conflict":0,"selected":[]})
    add("known_domain",batch([row("WWW.A.INVALID.")],existingDomains=["a.invalid"]),
        {"counts.existing":1,"counts.qualified":0,"selected":[]})
    add("normalized_replay",batch([row(),row("www.a.invalid.",category=" Fixture Agency ",region=" FIXTURE DUBAI ")]),
        {"counts.duplicateRows":1,"counts.uniqueDomains":1,"counts.qualified":1,"selected.0.organizationKey":"a.invalid"})
    add("conflict_and_malformed",batch([row(),row(timing="later"),row("b.invalid"),row("b.invalid",approvedForReview="true")]),
        {"counts.conflict":2,"counts.malformedRows":1,"counts.uniqueDomains":2,"selected":[]})
    add("coverage_holds",batch([row("a.invalid",need="unknown"),row("b.invalid",timing="unknown"),row("c.invalid",budget="unknown"),
        row("d.invalid",sourceStatus="unavailable"),row("e.invalid",approvedForReview=False),row("f.invalid",region="fixture-other")]),
        {"counts.needsEvidence":3,"counts.unavailable":1,"counts.notApproved":1,"counts.nonmatching":1,"counts.uniqueDomains":6,"selected":[]})
    add("low_fit",batch([row("a.invalid",need="none"),row("b.invalid",budget="not_aligned"),row("c.invalid",need="possible",timing="later")]),
        {"counts.lowFit":3,"counts.qualified":0,"selected":[]})
    add("invalid_domain_and_privacy",batch([row("https://a.invalid"),row("b.invalid",contactEmail="fixture-private-marker",notes="fixture-private-marker")]),
        {"counts.malformedRows":1,"counts.unidentifiedRows":1,"counts.uniqueDomains":1,"selected.0.organizationKey":"b.invalid"})
    add("empty_batch",batch([]),{"counts.inputRows":0,"counts.uniqueDomains":0,"counts.qualified":0,"selected":[]})
    add("multi_criteria",batch([row("a.invalid",category="fixture-investor",region="fixture-abudhabi"),row("b.invalid",region="fixture-other")],
        criteria={"categories":["fixture-agency","fixture-investor"],"regions":["fixture-dubai","fixture-abudhabi"],"limit":5}),
        {"counts.nonmatching":1,"counts.qualified":1,"selected.0.category":"fixture-investor","selected.0.region":"fixture-abudhabi"})
    add("missing_suppression_ledger",{k:v for k,v in batch([]).items() if k!="suppressedDomains"},{},"Invalid synthetic batch contract")
    add("wrong_scope",batch([],scope="production"),{},"Invalid synthetic batch contract")
    return original,cases

def main():
    raw=(ROOT/SOURCE).read_bytes()
    source=json.loads(raw)
    original,cases=prepare(source)
    fingerprint=sha256(raw).hexdigest()
    code_fingerprint=sha256(source["nodes"][-1]["parameters"]["jsCode"].encode()).hexdigest()
    if sys.argv[1:]==["--preflight"]:
        print(json.dumps({"status":"preflight_only","workflow_sha256":fingerprint,"prepared_cases":[c[0] for c in cases]}))
        return
    assert not sys.argv[1:]
    assert shutil.which("n8n"),"n8n executable required"
    rows=[]
    with tempfile.TemporaryDirectory(prefix="n8n-b2b-qualification-") as folder:
        workspace=Path(folder)
        with socket.socket() as broker:
            broker.bind(("127.0.0.1",0))
            port=str(broker.getsockname()[1])
        env={**os.environ,"DB_TYPE":"sqlite","N8N_USER_FOLDER":folder,
            "N8N_DIAGNOSTICS_ENABLED":"false","N8N_VERSION_NOTIFICATIONS_ENABLED":"false",
            "N8N_TEMPLATES_ENABLED":"false","N8N_LOG_LEVEL":"info","N8N_RUNNERS_ENABLED":"true",
            "N8N_RUNNERS_BROKER_PORT":port,"NODE_FUNCTION_ALLOW_BUILTIN":"","NODE_FUNCTION_ALLOW_EXTERNAL":"",
            "N8N_RUNNERS_INSECURE_MODE":"false","N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS":"true"}
        version=invoke(env,"--version").stdout.strip().splitlines()[-1]
        assert version=="2.50.6",version
        imports=workspace/"imports"
        imports.mkdir()
        workflows=[original]+[c[1] for c in cases]
        for i,w in enumerate(workflows):
            (imports/f"fixture-{i}.json").write_text(json.dumps(w),encoding="utf-8")
        invoke(env,"import:workflow","--separate",f"--input={imports}")
        exported=workspace/"roundtrip.json"
        invoke(env,"export:workflow","--all",f"--output={exported}")
        actual={w["name"]:w for w in json.loads(exported.read_text())}
        assert set(actual)=={w["name"] for w in workflows}
        for w in workflows:
            out=actual[w["name"]]
            assert_safe(out)
            assert round_trip_config(w)==round_trip_config(out)
            assert w["connections"]==out["connections"]
        rows.append({"case":"inactive_original_round_trip","status":"passed","inactive":True,"workflow_sha256":fingerprint})
        for name,w,expected,reject in cases:
            out=actual[w["name"]]
            cli=invoke(env,"execute",f"--id={out['id']}","--rawOutput",allow_failure=True)
            if reject:
                # n8n CLI may return error execution JSON or a nonzero exit plus the error text.
                try:
                    result=read_result(cli.stdout)
                except (ValueError,KeyError):
                    result=None
                assert cli.returncode or (result and result.get("error")),name
                error_text=json.dumps(result.get("error")) if result and result.get("error") else cli.stdout+cli.stderr
                assert reject in error_text,(name,"expected rejection absent")
                rows.append({"case":name,"status":"passed","expected_rejection":reject,"assertions":{"error_detected":True,"reason_matched":True}})
                continue
            result=read_result(cli.stdout)
            assert cli.returncode==0 and result and not result.get("error"),name
            assert result.get("lastNodeExecuted")==TERMINAL
            assert set(result["runData"])=={n["name"] for n in w["nodes"]}
            report=result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            assert "fixture-private-marker" not in json.dumps(report)
            assert set(report)=={"scope","batchId","criteria","policy","counts","selected","reviewRequired","contactExtractionEnabled","outreachEnabled","writeEnabled"}
            c=report["counts"]
            assert c["uniqueDomains"]==sum(c[k] for k in ["conflict","suppressed","existing","unavailable","notApproved","nonmatching","needsEvidence","lowFit","qualified"])
            assert c["qualified"]==c["selected"]+c["deferred"] and c["selected"]==len(report["selected"])
            for selected in report["selected"]:
                assert set(selected)=={"organizationKey","category","region","qualificationScore","priority","evidenceId","reviewRequired"}
                assert selected["reviewRequired"] is True
            observed={}
            for key,value in expected.items():
                got=field(report,key)
                assert got==value,(name,key,got,value)
                observed[key]=got
            rows.append({"case":name,"status":"passed","assertions":observed,"terminal_node":TERMINAL,"round_trip_inactive":True})
    print(json.dumps({"scope":"Native isolated n8n fictional organization qualification only","n8n_version":version,
        "workflow_sha256":fingerprint,"code_sha256":code_fingerprint,"passes":len(rows),"cases":rows,
        "assertion_count":sum(len(r.get("assertions",{})) for r in rows),"production_changes":False,"provider_requests":0},indent=2))

if __name__=="__main__":
    main()
