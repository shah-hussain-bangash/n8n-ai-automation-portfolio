"""Native isolated n8n quota-aware transfer planning with fictional metadata only."""
import copy,json,os,shutil,socket,sys,tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke,read_result,assert_safe,round_trip_config
ROOT=Path(__file__).resolve().parents[1]
SOURCE="examples/drive-quota-guard/transfer-planning-candidate/workflow.json"
TERMINAL="Plan safe fictional file transfers"
SEED="Seed fictional transfer batch"
H="a"*64
H2="b"*64
def route(**overrides):
    return {"sourceFolder":"fixture-source-a","destinationFolder":"fixture-destination-a","quotaScope":"fixture-quota-a","maxBytes":1000,"allowedMime":["application/pdf","image/png"],**overrides}
def quota(**overrides):
    return {"quotaScope":"fixture-quota-a","state":"available","observedAt":"2026-12-30T09:59:00Z","availableRequests":12,"availableBytes":1000,"retryAfterSeconds":0,**overrides}
def row(eventId="fixture-event-a",**overrides):
    return {"eventId":eventId,"fileId":"fixture-file-a","version":"fixture-version-a","sourceFolder":"fixture-source-a","type":"file_created","mime":"application/pdf","bytes":100,"sha256":H,**overrides}
def ledger(**overrides):
    return {"fileId":"fixture-file-a","version":"fixture-version-a","destinationFolder":"fixture-destination-a","expectedBytes":100,"expectedSha256":H,"state":"verified","readbackBytes":100,"readbackSha256":H,"readbackFolder":"fixture-destination-a",**overrides}
def batch(events,**overrides):
    return {"scope":"synthetic_offline_only","batchId":"fixture-batch-a","asOf":"2026-12-30T10:00:00Z","routes":[route()],"quotas":[quota()],"events":events,"ledger":[],**overrides}
def field(report,key):
    for part in key.split("."):
        report=report[int(part)] if isinstance(report,list) else report[part]
    return report
def edge(node):
    return {"main":[[{"node":node,"type":"main","index":0}]]}

def prepare(source):
    assert_safe(source)
    trigger,terminal=source["nodes"]
    assert trigger["type"]=="n8n-nodes-base.manualTrigger"
    assert terminal["type"]=="n8n-nodes-base.code" and terminal["name"]==TERMINAL
    assert source["connections"]=={trigger["name"]:edge(TERMINAL)}
    original=copy.deepcopy(source)
    original["id"]="QuotaPlanNative0000"
    common={"scope":"synthetic_offline_only","policy":"fixture-transfer-plan-v1","transferEnabled":False,"writeEnabled":False,
        "deleteEnabled":False,"automaticRetries":0,"requiresHumanReview":True}
    cases=[]
    def add(name,payload,expected,seeded=True):
        w=copy.deepcopy(source)
        w["id"]="QuotaPlanNative"+str(len(cases)+1).zfill(4)
        w["name"]="Transfer plan synthetic "+name
        if seeded:
            seed={"name":SEED,"id":"373a9fe7-bd04-4bee-90aa-000000000423","type":"n8n-nodes-base.code",
                "typeVersion":2,"position":[120,0],"parameters":{"jsCode":"return [{json:"+json.dumps(payload)+"}];"}}
            w["nodes"].insert(1,seed)
            w["connections"]={trigger["name"]:edge(SEED),SEED:edge(TERMINAL)}
        assert w["nodes"][-1]==terminal
        assert_safe(w)
        cases.append((name,w,{**common,**expected}))
    def invalid(name,payload,reason,seeded=True):
        add(name,payload,{"status":"rejected","reason":reason,"decisions":[],"quotaPlans":[]},seeded)
    add("available",batch([row()]),{"status":"review_only","counts.reviewCandidate":1,"decisions.0.expectedSha256":H,"decisions.0.expectedBytes":100,"quotaPlans.0.plannedRequests":3,"quotaPlans.0.remainingRequests":9,"quotaPlans.0.remainingBytes":900})
    add("shared_budget",batch([row("fixture-event-b",fileId="fixture-file-b"),row()],quotas=[quota(availableRequests=3)]),{"counts.reviewCandidate":1,"counts.budgetDeferred":1,"decisions.0.fileId":"fixture-file-a","decisions.1.disposition":"budgetDeferred","quotaPlans.0.remainingRequests":0})
    add("byte_budget",batch([row()],quotas=[quota(availableBytes=99)]),{"counts.budgetDeferred":1,"quotaPlans.0.plannedRequests":0,"quotaPlans.0.remainingBytes":99})
    add("independent_quotas",batch([row(),row("fixture-event-b",fileId="fixture-file-b",sourceFolder="fixture-source-b")],
        routes=[route(),route(sourceFolder="fixture-source-b",destinationFolder="fixture-destination-b",quotaScope="fixture-quota-b")],
        quotas=[quota(availableRequests=3),quota(quotaScope="fixture-quota-b",availableRequests=3)]),{"counts.reviewCandidate":2,"quotaPlans.0.remainingRequests":0,"quotaPlans.1.remainingRequests":0})
    add("quota_retry_review",batch([row()],quotas=[quota(state="quota_exceeded",retryAfterSeconds=120)]),{"counts.quotaDeferred":1,"decisions.0.reviewNotBefore":"2026-12-30T10:01:00.000Z","quotaPlans.0.plannedRequests":0})
    add("quota_stale",batch([row()],quotas=[quota(observedAt="2026-12-30T09:54:59Z")]),{"counts.quotaStale":1,"quotaPlans.0.stale":True,"quotaPlans.0.plannedRequests":0})
    add("quota_fresh_boundary",batch([row()],quotas=[quota(observedAt="2026-12-30T09:55:00Z")]),{"counts.reviewCandidate":1,"quotaPlans.0.stale":False})
    add("provider_holds",batch([row(),row("fixture-event-b",fileId="fixture-file-b",sourceFolder="fixture-source-b")],
        routes=[route(),route(sourceFolder="fixture-source-b",destinationFolder="fixture-destination-b",quotaScope="fixture-quota-b")],
        quotas=[quota(state="forbidden"),quota(quotaScope="fixture-quota-b",state="unknown")]),{"counts.permissionHold":1,"counts.providerUnknown":1,"counts.reviewCandidate":0})
    add("route_media_size",batch([row("fixture-event-a",sourceFolder="fixture-other"),row("fixture-event-b",fileId="fixture-file-b",mime="application/x-executable"),row("fixture-event-c",fileId="fixture-file-c",bytes=1001)]),{"counts.routeMissing":1,"counts.typeBlocked":1,"counts.sizeBlocked":1,"counts.reviewCandidate":0})
    add("replay_and_manifest",batch([row(),row(),row("fixture-event-b"),row("fixture-event-c",fileId="fixture-file-c",type="other")]),{"counts.uniqueEvents":3,"counts.duplicateEvents":1,"counts.duplicateManifests":1,"counts.outOfScope":1,"counts.uniqueManifests":1,"counts.reviewCandidate":1})
    add("conflicting_manifest",batch([row(),row("fixture-event-b",sha256=H2)]),{"counts.manifestConflict":1,"counts.conflictingManifestRows":1,"counts.reviewCandidate":0,"quotaPlans.0.plannedRequests":0})
    add("different_version",batch([row(),row("fixture-event-b",version="fixture-version-b")]),{"counts.uniqueManifests":2,"counts.reviewCandidate":2,"quotaPlans.0.plannedRequests":6})
    add("verified_ledger",batch([row()],ledger=[ledger()],quotas=[quota(state="quota_exceeded")]),{"counts.alreadyVerified":1,"quotaPlans.0.plannedRequests":0})
    add("integrity_mismatch",batch([row()],ledger=[ledger(readbackSha256=H2)]),{"counts.integrityHold":1,"counts.reviewCandidate":0,"quotaPlans.0.plannedRequests":0})
    add("pending_uncertain",batch([row(),row("fixture-event-b",fileId="fixture-file-b")],ledger=[ledger(state="pending"),ledger(fileId="fixture-file-b",state="uncertain")]),{"counts.pendingHold":1,"counts.uncertainHold":1,"quotaPlans.0.plannedRequests":0})
    add("privacy",batch([row(filename="fixture-private-marker",content="fixture-private-marker",url="fixture-private-marker")]),{"counts.reviewCandidate":1,"decisions.0.destinationFolder":"fixture-destination-a"})
    add("empty_batch",batch([]),{"counts.uniqueEvents":0,"counts.uniqueManifests":0,"decisions":[],"quotaPlans.0.plannedRequests":0})
    invalid("conflicting_replay",batch([row(),row(bytes=101)]),"conflicting_replay")
    invalid("route_chain",batch([],routes=[route(destinationFolder="fixture-source-b"),route(sourceFolder="fixture-source-b")]),"route_chain_or_loop")
    invalid("missing_verified_readback",batch([],ledger=[{k:v for k,v in ledger().items() if k!="readbackSha256"}]),"invalid_readback")
    invalid("bare_trigger",None,"invalid_batch",False)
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
    with tempfile.TemporaryDirectory(prefix="n8n-transfer-planning-") as folder:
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
        for name,w,expected in cases:
            out=actual[w["name"]]
            cli=invoke(env,"execute",f"--id={out['id']}","--rawOutput",allow_failure=True)
            result=read_result(cli.stdout)
            assert cli.returncode==0 and result and not result.get("error"),name
            assert result.get("lastNodeExecuted")==TERMINAL
            assert set(result["runData"])=={n["name"] for n in w["nodes"]}
            report=result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
            assert "fixture-private-marker" not in json.dumps(report) and "fixture-event-a" not in json.dumps(report)
            if report["status"]=="review_only":
                c=report["counts"]
                assert c["inputEvents"]==c["uniqueEvents"]+c["duplicateEvents"]
                assert c["uniqueEvents"]==c["outOfScope"]+c["uniqueManifests"]+c["duplicateManifests"]+c["conflictingManifestRows"]
                assert c["uniqueManifests"]==len(report["decisions"])
                assert c["reviewCandidate"]*3==sum(q["plannedRequests"] for q in report["quotaPlans"])
                assert all(q["remainingRequests"]>=0 and q["remainingBytes"]>=0 for q in report["quotaPlans"])
                assert all(d["requiresHumanReview"] is True for d in report["decisions"])
            else:
                assert report["status"]=="rejected" and report["decisions"]==[] and report["quotaPlans"]==[]
            observed={}
            for key,value in expected.items():
                got=field(report,key)
                assert got==value,(name,key,got,value)
                observed[key]=got
            rows.append({"case":name,"status":"passed","assertions":observed,"terminal_node":TERMINAL,"round_trip_inactive":True})
    print(json.dumps({"scope":"Native isolated n8n fictional quota-aware transfer planning only","n8n_version":version,
        "workflow_sha256":fingerprint,"code_sha256":code_fingerprint,"passes":len(rows),"cases":rows,
        "assertion_count":sum(len(r.get("assertions",{})) for r in rows),"production_changes":False,"provider_requests":0},indent=2))
if __name__=="__main__":
    main()
