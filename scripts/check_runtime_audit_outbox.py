"""PostgreSQL reference rehearsal for atomic audit + simulated delivery. No live integration."""
import copy
import json
import os
import re
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCHEMA=ROOT/"examples/runtime-audit-outbox/schema.sql"
WORKFLOW=ROOT/"examples/runtime-incident-monitoring/workflow.json"
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
LABEL="fixture-worker-"
T="2026-12-30T10:"
def at(minute,second=0):return f"{T}{minute:02d}:{second:02d}.000Z"
def event(i,minute,service="n8n",signal="availability",status="fail"):
    return {"id":f"evt-{i}","service":service,"signal":signal,"status":status,"at":at(minute)}
def run(args,data=None,env=None,ok=True):
    p=subprocess.run(args,input=data,capture_output=True,env=env,timeout=180)
    if ok and p.returncode:raise RuntimeError("subprocess failed: "+args[0])
    return p
def reduce(events,asof,previous=None):
    code='const fs=require("fs");const w=JSON.parse(fs.readFileSync(process.argv[1]));const i=JSON.parse(fs.readFileSync(0));const f=new Function("$input",w.nodes[2].parameters.jsCode);console.log(JSON.stringify(f({first:()=>({json:i})})[0].json));'
    payload={"fixtureOnly":True,"events":events,"asOf":asof}
    if previous is not None:payload["previous"]=previous
    return json.loads(run(["node","-e",code,str(WORKFLOW)],json.dumps(payload).encode()).stdout)
def q(value):return "'"+str(value).replace("'","''")+"'"
def call(fn,*args):return "SELECT "+fn+"("+",".join("NULL" if x is None else str(x) if isinstance(x,int) else q(x) for x in args)+");"
def main():
    initial=reduce([event(1,1),event(2,2)],at(3))
    assert initial["status"]=="fixture_evaluated" and len(initial["alerts"])==1
    recovery=reduce([event(3,4,status="ok")],at(4),initial["checkpoint"])
    assert recovery["alerts"][0]["transition"]=="resolved"
    nextbatch=reduce([event(4,16,"postgres","backup")],at(16),recovery["checkpoint"])
    assert len(nextbatch["alerts"])==1
    if sys.argv[1:]==["--preflight"]:
        print(json.dumps({"preflight":"passed","reducer_batches":3,"production_changes":False}))
        return
    assert not sys.argv[1:]
    name="audit-outbox-"+secrets.token_hex(6); checks=[]; stage="postgres startup"; started=time.monotonic()
    report={"scope":"isolated PostgreSQL reference with exact local incident reducer and simulated receipt sink","postgres_image":PG,"production_changes":False,"notifications_sent":0}
    def db(sql,ok=True):
        p=run(["docker","exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-v","VERBOSITY=verbose","-U","postgres","-d","postgres"],sql.encode(),ok=False)
        if ok and p.returncode:
            err=p.stderr.decode(errors="replace")
            match=re.search(r"ERROR:\s+([0-9A-Z]{5}):",err)
            if match:report["sqlstate"]=match.group(1)
            if stage=="schema install":report["schema_error"]=err.splitlines()[0][:240] if err else "no error text"
            raise RuntimeError("database statement failed at "+stage)
        return p.stdout.decode().strip() if ok else p
    def good(label,actual,expected):
        nonlocal stage
        stage=label
        assert actual==expected
        checks.append(label)
    def bad(label,sql,expected):
        nonlocal stage
        stage=label
        r=db(sql,ok=False)
        assert r.returncode!=0 and expected in r.stderr.decode()
        checks.append(label)
    def apply(i,v,p):return call("apply_batch",f"batch-{i}",v,json.dumps(p))
    def snapshot():
        return json.loads(db("""SELECT jsonb_build_object('version',(SELECT version FROM audit_checkpoint),
           'events',(SELECT count(*) FROM audit_event),'batches',(SELECT count(*) FROM audit_batch),
           'alerts',(SELECT count(*) FROM alert_outbox),'receipts',(SELECT count(*) FROM fixture_receiver),
           'escalations',(SELECT count(*) FROM escalation_queue));"""))
    def claim(worker,now):
        v=db(call("claim_alert",LABEL+str(worker),now))
        return json.loads(v) if v else None
    def send(alert,now):return db(call("fixture_send",alert["alertId"],alert["worker"],alert["attempt"],now))
    def finish(alert,now,outcome,receipt=None):
        return db(call("complete_alert",alert["alertId"],alert["worker"],alert["attempt"],now,outcome,receipt))
    def counts():
        return snapshot()
    def ready():
        for _ in range(50):
            r=run(["docker","exec",name,"pg_isready","-h","127.0.0.1","-U","postgres"],ok=False)
            if not r.returncode:return
            time.sleep(1)
        raise RuntimeError("postgres readiness timed out")
    try:
        run(["docker","run","-d","--name",name,"--network","none","--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG],
            env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        ready()
        report["postgres_version"]=db("SHOW server_version;")
        stage="schema install"
        db(SCHEMA.read_text())
        good("empty_checkpoint",counts(),{"version":0,"events":0,"batches":0,"alerts":0,"receipts":0,"escalations":0})
        good("atomic_batch_commit",db(apply(1,0,initial)),"committed")
        good("audit_outbox_counts",counts(),{"version":1,"events":2,"batches":1,"alerts":1,"receipts":0,"escalations":0})
        good("identical_batch_replay",db(apply(1,0,initial)),"duplicate")
        saved=counts()
        conflict=copy.deepcopy(initial);conflict["duplicates"]=1
        bad("conflicting_batch_rejected",apply(1,0,conflict),"conflicting_batch_replay")
        bad("stale_version_rejected",apply(2,0,recovery),"stale_checkpoint")
        malicious=copy.deepcopy(recovery);malicious["auditEvents"][0]["private"]="CANARY_PRIVATE_STRING"
        bad("raw_audit_field_rejected",apply(2,1,malicious),"invalid_audit_projection")
        tampered=copy.deepcopy(recovery);tampered["checkpoint"]["history"][-1]["status"]="fail"
        bad("tampered_checkpoint_rejected",apply(2,1,tampered),"checkpoint_history_mismatch")
        bad_alert=copy.deepcopy(recovery);bad_alert["alerts"][0]["private"]="CANARY_PRIVATE_STRING"
        bad("invalid_alert_rolls_back_audit",apply(2,1,bad_alert),"invalid_alert_projection")
        good("failed_transactions_leave_no_rows",counts(),saved)
        good("persisted_history_matches_reducer",json.loads(db("SELECT audit_history();")),initial["checkpoint"]["history"])
        good("recovery_batch_committed",db(apply(2,1,recovery)),"committed")
        good("recovery_outbox_pair",counts(),{"version":2,"events":3,"batches":2,"alerts":2,"receipts":0,"escalations":0})
        stage="concurrent workers"
        # Two parallel claims on one eligible opening; the resolution remains blocked.
        with ThreadPoolExecutor(max_workers=2) as ex:
            claims=list(ex.map(lambda w:claim(w,at(5)),[1,2]))
        good("concurrent_claim_single_owner",sum(x is not None for x in claims),1)
        first=next(x for x in claims if x)
        good("opening_claimed_before_resolution",first["alertId"],"incident-evt-2:opened")
        good("resolution_waits_for_opening",claim(3,at(5,1)),None)
        bad("missing_receipt_rejected",call("complete_alert",first["alertId"],first["worker"],1,at(5,1),"sent","fabricated"),"missing_receipt")
        bad("wrong_worker_fenced",call("fixture_send",first["alertId"],LABEL+"99",1,at(5,2)),"invalid_or_expired_lease")
        receipt=send(first,at(5,3))
        good("simulated_receiver_receipt",receipt,"fixture-receipt-incident-evt-2:opened")
        good("receiver_idempotency",send(first,at(5,4)),receipt)
        good("receiver_one_row",counts()["receipts"],1)
        stage="lost acknowledgement"
        second=claim(3,at(6,1))
        good("expired_lease_reclaimed",second["attempt"],2)
        bad("old_worker_fenced_after_reclaim",call("complete_alert",first["alertId"],first["worker"],1,at(6,2),"sent",receipt),"invalid_or_expired_lease")
        good("lost_ack_retry_same_receipt",send(second,at(6,2)),receipt)
        good("lost_ack_no_duplicate_receiver",counts()["receipts"],1)
        good("receipt_acknowledged",finish(second,at(6,3),"sent",receipt),"sent")
        stage="resolution retry"
        resolution=claim(4,at(6,4))
        good("resolution_now_eligible",resolution["alertId"],"incident-evt-2:resolved")
        good("retry_one_scheduled",finish(resolution,at(6,5),"retry"),"retry_scheduled")
        good("retry_before_due_denied",claim(4,at(7,4)),None)
        again=claim(4,at(7,5))
        good("retry_attempt_two",again["attempt"],2)
        good("retry_two_scheduled",finish(again,at(7,6),"retry"),"retry_scheduled")
        good("second_backoff_not_due",claim(4,at(9,5)),None)
        last=claim(4,at(9,6))
        good("retry_attempt_three",last["attempt"],3)
        good("attempt_limit_dead",finish(last,at(9,7),"retry"),"dead")
        good("one_escalation_record",counts()["escalations"],1)
        good("dead_alert_not_claimed",claim(5,at(10)),None)
        good("new_backup_batch",db(apply(3,2,nextbatch)),"committed")
        stage="lease expiry escalation"
        a=claim(5,at(16,1));b=claim(6,at(17,1));c=claim(7,at(18,1))
        good("three_lease_attempts",[a["attempt"],b["attempt"],c["attempt"]],[1,2,3])
        good("expired_final_lease_dead",claim(8,at(19,1)),None)
        good("expired_final_lease_escalates",counts()["escalations"],2)
        good("repeat_claim_escalation_dedup",claim(8,at(20)),None)
        good("two_distinct_escalation_rows",counts()["escalations"],2)
        good("final_state_counts",counts(),{"version":3,"events":4,"batches":3,"alerts":3,"receipts":1,"escalations":2})
        stage="restart persistence"
        run(["docker","restart",name]);ready()
        good("restart_durable_counts",counts(),{"version":3,"events":4,"batches":3,"alerts":3,"receipts":1,"escalations":2})
        good("restart_receipt_preserved",db("SELECT receipt FROM fixture_receiver;"),receipt)
        good("restart_terminal_states",db("SELECT string_agg(state,',' ORDER BY alert_id) FROM alert_outbox;"),"sent,dead,dead")
        good("restart_history_matches",json.loads(db("SELECT audit_history();")),nextbatch["checkpoint"]["history"])
        report.update(status="passed",checks=checks,passed=len(checks),expected=47,final_counts=counts())
        assert len(checks)==47
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,checks=checks,passed=len(checks),expected=47)
    finally:
        cleanup=run(["docker","rm","-f","-v",name],ok=False).returncode==0
        report["cleanup_success"]=cleanup
        report["elapsed_seconds"]=round(time.monotonic()-started,1)
        report["limitations"]="PostgreSQL reference and local exact reducer; not native n8n connector, real receivers, production RBAC, external exactly-once, or live acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)

if __name__=="__main__":main()
