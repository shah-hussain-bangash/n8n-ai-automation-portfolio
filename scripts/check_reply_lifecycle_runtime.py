"""Native isolated n8n reply lifecycle rehearsal with fictional reply records only."""
import copy,json,os,shutil,socket,sys,tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke,read_result,assert_safe,round_trip_config

ROOT=Path(__file__).resolve().parents[1]
SOURCE="examples/reply-pool-review/lifecycle-candidate/workflow.json"
TERMINAL="Review cross-channel reply evidence"
SEED="Seed fictional reply batch"

def row(eventId="fixture-event-a", **overrides):
    return {"eventId":eventId,"leadId":"fixture-lead-a","channel":"email","intent":"interested",
        "evidenceId":"fixture-evidence-a","occurredAt":"2026-12-29T10:00:00Z",**overrides}
def lead(leadId="fixture-lead-a",followupReviewAllowed=True):
    return {"leadId":leadId,"followupReviewAllowed":followupReviewAllowed}
def batch(events,**overrides):
    return {"scope":"synthetic_offline_only","batchId":"fixture-batch-a","asOf":"2026-12-30T10:00:00Z",
        "knownLeads":[lead()],"suppressedLeads":[],"coverage":{"email":"complete","whatsapp":"complete"},
        "events":events,**overrides}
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
    original["id"]="ReplyLifeNative0000"
    common={"scope":"synthetic_offline_only","policy":"fixture-reply-v1","sendEnabled":False,
        "writeEnabled":False,"followupSchedulingEnabled":False,"requiresHumanReview":True}
    cases=[]
    def add(name,payload,expected,seeded=True):
        w=copy.deepcopy(source)
        w["id"]="ReplyLifeNative"+str(len(cases)+1).zfill(4)
        w["name"]="Reply lifecycle synthetic "+name
        if seeded:
            seed={"name":SEED,"id":"373a9fe7-bd04-4bee-90aa-000000000413","type":"n8n-nodes-base.code",
                "typeVersion":2,"position":[120,0],"parameters":{"jsCode":"return [{json:"+json.dumps(payload)+"}];"}}
            w["nodes"].insert(1,seed)
            w["connections"]={trigger["name"]:edge(SEED),SEED:edge(TERMINAL)}
        assert w["nodes"][-1]==terminal
        assert_safe(w)
        cases.append((name,w,{**common,**expected}))
    def invalid(name,payload,reason,seeded=True):
        add(name,payload,{"status":"rejected","reason":reason,"decisions":[],"candidates":[],"suppressionReview":[]},seeded)
    add("interest",batch([row()]),{"status":"review_only","coverageComplete":True,"counts.selected":1,
        "decisions.0.disposition":"reviewCandidate","candidates.0.reason":"interest_review","candidates.0.requiresHumanReview":True})
    add("question_priority",batch([row(),row("fixture-event-b",channel="whatsapp",intent="question")]),
        {"counts.uniqueEvents":2,"counts.reviewedLeads":1,"counts.selected":1,"candidates.0.reason":"question_review"})
    add("cross_channel_opt_out",batch([row(),row("fixture-event-b",channel="whatsapp",intent="opt_out",occurredAt="2025-01-01T00:00:00Z")]),
        {"counts.suppressed":1,"counts.selected":0,"candidates":[],"suppressionReview.0.reason":"opt_out_observed","suppressionReview.0.leadId":"fixture-lead-a"})
    add("existing_suppression",batch([row("fixture-event-a",intent="opt_out")],suppressedLeads=["fixture-lead-a"]),
        {"counts.suppressed":1,"candidates":[],"suppressionReview":[]})
    add("partial_coverage",batch([row()],coverage={"email":"complete","whatsapp":"partial"}),
        {"coverageComplete":False,"counts.coverageHold":1,"counts.selected":0,"candidates":[]})
    add("partial_opt_out",batch([row("fixture-event-a",intent="opt_out")],coverage={"email":"partial","whatsapp":"unavailable"}),
        {"coverageComplete":False,"counts.suppressed":1,"suppressionReview.0.reason":"opt_out_observed"})
    add("unresolved_opt_out",batch([row(),row("fixture-event-b",leadId="fixture-other",intent="opt_out")]),
        {"counts.unmatchedOptOut":1,"counts.unmatchedEvents":1,"counts.unresolvedOptOutHold":1,"candidates":[],"suppressionReview":[]})
    add("permission_denied",batch([row()],knownLeads=[lead(followupReviewAllowed=False)]),
        {"counts.followupNotAllowed":1,"counts.selected":0,"candidates":[]})
    add("freshness_boundary",batch([row("fixture-event-a",occurredAt="2026-11-30T10:00:00Z"),
        row("fixture-event-b",leadId="fixture-lead-b",occurredAt="2026-11-30T09:59:59Z")],knownLeads=[lead(),lead("fixture-lead-b")]),
        {"counts.stale":1,"counts.selected":1,"candidates.0.leadId":"fixture-lead-a","decisions.1.disposition":"stale"})
    add("negative_and_automatic",batch([row(),row("fixture-event-b",intent="not_interested"),
        row("fixture-event-c",leadId="fixture-lead-b",intent="automatic_reply")],knownLeads=[lead(),lead("fixture-lead-b")]),
        {"counts.negativeOrConflicting":1,"counts.uncertain":1,"counts.selected":0})
    add("channel_scoped_replay",batch([row(),row(),row(channel="whatsapp")]),
        {"counts.inputEvents":3,"counts.uniqueEvents":2,"counts.duplicateEvents":1,"counts.selected":1})
    add("privacy_and_unmatched",batch([row(messageBody="fixture-private-marker",phone="fixture-private-marker"),
        row("fixture-event-b",leadId="fixture-other")]),{"counts.unmatchedEvents":1,"counts.matchedEvents":1,"counts.selected":1})
    add("empty_batch",batch([]),{"counts.inputEvents":0,"counts.uniqueEvents":0,"counts.reviewedLeads":0,"counts.selected":0})
    invalid("conflicting_replay",batch([row(),row(intent="opt_out")]),"conflicting_replay")
    invalid("future_event",batch([row(occurredAt="2026-12-31T00:00:00Z")]),"invalid_event")
    invalid("missing_coverage",batch([],coverage={"email":"complete"}),"invalid_batch")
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
    with tempfile.TemporaryDirectory(prefix="n8n-reply-lifecycle-") as folder:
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
            assert "fixture-private-marker" not in json.dumps(report) and "fixture-other" not in json.dumps(report)
            assert "fixture-event-a" not in json.dumps(report) and "fixture-evidence-a" not in json.dumps(report)
            if report["status"]=="review_only":
                c=report["counts"]
                assert c["inputEvents"]==c["uniqueEvents"]+c["duplicateEvents"]
                assert c["uniqueEvents"]==c["matchedEvents"]+c["unmatchedEvents"]
                assert c["reviewedLeads"]==sum(c[k] for k in ["suppressed","negativeOrConflicting","uncertain","stale","followupNotAllowed","coverageHold","unresolvedOptOutHold","reviewCandidate"])
                assert c["selected"]==c["reviewCandidate"]==len(report["candidates"])
                for bucket in ["decisions","candidates","suppressionReview"]:
                    assert all(x["requiresHumanReview"] is True for x in report[bucket])
            else:
                assert report["status"]=="rejected" and report["candidates"]==[] and report["decisions"]==[] and report["suppressionReview"]==[]
            observed={}
            for key,value in expected.items():
                got=field(report,key)
                assert got==value,(name,key,got,value)
                observed[key]=got
            rows.append({"case":name,"status":"passed","assertions":observed,"terminal_node":TERMINAL,"round_trip_inactive":True})
    print(json.dumps({"scope":"Native isolated n8n fictional cross-channel reply lifecycle only","n8n_version":version,
        "workflow_sha256":fingerprint,"code_sha256":code_fingerprint,"passes":len(rows),"cases":rows,
        "assertion_count":sum(len(r.get("assertions",{})) for r in rows),"production_changes":False,"provider_requests":0},indent=2))
if __name__=="__main__":
    main()
