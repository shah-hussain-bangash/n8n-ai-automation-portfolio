"""Disposable PostgreSQL queue laboratory. No external jobs or provider actions."""
import json, os, re, secrets, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
SCHEMA=ROOT/"examples/runtime-retry-queue-postgres/schema.sql"
def run(args,data=None,env=None,ok=True):
    r=subprocess.run(args,input=data,capture_output=True,env=env,timeout=180)
    if ok and r.returncode:raise RuntimeError("subprocess failed: "+args[0])
    return r
def docker(*args,**kw):return run(["docker",*args],**kw)
def q(v):return "NULL" if v is None else str(v) if isinstance(v,int) else "'"+str(v).replace("'","''")+"'"
def at(seconds):
    from datetime import datetime,timezone,timedelta
    return (datetime(2026,12,30,10,tzinfo=timezone.utc)+timedelta(seconds=seconds)).isoformat()
def call(fn,*args):return "SELECT retry_lab."+fn+"("+",".join(q(a) for a in args)+");"
def main():
    name="retry-queue-"+secrets.token_hex(6);checks=[];stage="startup";start=time.monotonic()
    report={"scope":"isolated PostgreSQL durable retry queue fixture lab","postgres_image":PG,"production_changes":False,"external_effects":0}
    def db(sql,ok=True):
        r=docker("exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=("SET TIME ZONE 'UTC';\n"+sql).encode(),ok=False)
        if ok and r.returncode:
            err=r.stderr.decode(errors="replace")
            report["sql_error"]=next((line[:240] for line in err.splitlines() if "ERROR:" in line),"no error text")
            raise RuntimeError("database statement failed")
        return r.stdout.decode().strip() if ok else r
    def test(label,f):
        nonlocal stage
        stage=label
        assert f()
        checks.append(label)
    def eq(label,actual,expected):
        test(label,lambda:actual==expected)
    def bad(label,sql,expected):
        def rejected():
            r=db(sql,ok=False)
            return r.returncode!=0 and expected in r.stderr.decode()
        test(label,rejected)
    def reset():db("TRUNCATE retry_lab.dead_letter,retry_lab.attempt_log,retry_lab.job;")
    def enqueue(j,mode="read_only",s=0):return db(call("enqueue",j,mode,at(s)))
    def claim(w,l,s):
        v=db(call("claim",w,l,at(s)))
        return json.loads(v) if v else None
    def finish(j,l,w,s,kind="failure",err="timeout",outcome="not_applied",delay=0):
        return db(call("finish",j,l,w,at(s),kind,err,outcome,delay))
    def recover(j,a,r,s):return db(call("recover",j,a,r,at(s)))
    def row(j):
        return json.loads(db("SELECT to_jsonb(j) FROM retry_lab.job j WHERE job_id="+q(j)+";"))
    def counts():
        return db("SELECT (SELECT count(*) FROM retry_lab.job)||','||(SELECT count(*) FROM retry_lab.attempt_log)||','||(SELECT count(*) FROM retry_lab.dead_letter);")
    def ready():
        for _ in range(40):
            if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:return
            time.sleep(1)
        raise RuntimeError("database readiness timeout")
    try:
        docker("run","-d","--name",name,"--network","none","--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        ready()
        report["postgres_version"]=db("SHOW server_version;")
        test("isolated_no_network_no_published_port",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none" and not json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["PortBindings"])
        stage="schema installation";db(SCHEMA.read_text())
        eq("empty_queue",counts(),"0,0,0")
        eq("initial_enqueue",enqueue("job-a"),"enqueued")
        eq("identical_enqueue_noop",enqueue("job-a"),"duplicate")
        bad("conflicting_enqueue_mode",call("enqueue","job-a","idempotent_write",at(0)),"conflicting_enqueue")
        bad("conflicting_enqueue_timestamp",call("enqueue","job-a","read_only",at(1)),"conflicting_enqueue")
        bad("invalid_enqueue",call("enqueue","job-!",None,at(0)),"invalid_enqueue")
        eq("enqueue_reconciliation",counts(),"1,0,0")
        eq("not_due_before_creation",claim("worker-a","lease-a",-1),None)
        a=claim("worker-a","lease-a",0)
        test("first_claim_fencing",lambda:a["jobId"]=="job-a" and a["attempt"]==1 and a["generation"]==0 and a["idempotencyKey"]=="job-a")
        eq("second_claim_blocked",claim("worker-b","lease-b",0),None)
        bad("wrong_worker_rejected",call("finish","job-a","lease-a","worker-b",at(1),"success",None,None,0),"stale_lease")
        bad("early_expiry_rejected",call("expire","job-a","lease-a","worker-a",at(119)),"lease_clock_invalid")
        bad("late_success_rejected",call("finish","job-a","lease-a","worker-a",at(120),"success",None,None,0),"lease_clock_invalid")
        bad("invalid_retry_hint",call("finish","job-a","lease-a","worker-a",at(1),"failure","timeout","not_applied",10),"invalid_failure")
        eq("first_failure_retry",finish("job-a","lease-a","worker-a",1),"retry_wait")
        eq("exact_settlement_replay",finish("job-a","lease-a","worker-a",1),"duplicate")
        bad("conflicting_settlement_rejected",call("finish","job-a","lease-a","worker-a",at(1),"success",None,None,0),"conflicting_or_stale_settlement")
        eq("retry_not_early",claim("worker-b","lease-b",60),None)
        second=claim("worker-b","lease-b",61)
        test("retry_at_deadline",lambda:second["attempt"]==2 and second["idempotencyKey"]==a["idempotencyKey"])
        bad("old_ack_cannot_change_new_lease",call("finish","job-a","lease-a","worker-a",at(62),"success",None,None,0),"conflicting_or_stale_settlement")
        bad("lease_token_reuse_rejected",call("claim","worker-a","lease-a",at(62)),"lease_reused")
        eq("second_failure_retry",finish("job-a","lease-b","worker-b",62,err="unavailable"),"retry_wait")
        eq("second_backoff_not_early",claim("worker-c","lease-c",361),None)
        eq("third_attempt",claim("worker-c","lease-c",362)["attempt"],3)
        eq("retry_exhaustion_dead_letter",finish("job-a","lease-c","worker-c",363),"dead_letter")
        eq("exhaustion_preserves_history",counts(),"1,3,1")
        eq("dead_letter_no_claim",claim("worker-a","lease-d",1000),None)
        eq("dead_letter_reason",row("job-a")["reason"],"retry_exhausted")
        eq("approved_recovery",recover("job-a","approval-a","safe_idempotent",364),"pending")
        eq("identical_recovery_replay",recover("job-a","approval-a","safe_idempotent",364),"duplicate")
        eq("recovery_keeps_history",counts(),"1,3,1")
        r=claim("worker-a","lease-d",364)
        test("recovery_fencing_generation",lambda:r["generation"]==1 and r["attempt"]==1 and r["idempotencyKey"]=="job-a")
        eq("permanent_failure_no_retry",finish("job-a","lease-d","worker-a",365,err="permanent"),"dead_letter")
        bad("recovery_generation_limit",call("recover","job-a","approval-b","confirmed_not_applied",at(366)),"recovery_not_allowed")
        eq("two_dead_letters_durable",counts(),"1,4,2")
        eq("recovery_audit_receipt",db("SELECT approval_id||','||reconciliation FROM retry_lab.dead_letter WHERE job_id='job-a' AND generation=0;"),"approval-a,safe_idempotent")
        reset()
        enqueue("job-b","non_idempotent");claim("worker-a","lease-a",0)
        eq("non_idempotent_unknown_review",finish("job-b","lease-a","worker-a",1,outcome="unknown"),"review_required")
        bad("unsafe_recovery_rejected",call("recover","job-b","approval-u","safe_idempotent",at(2)),"unsafe_recovery")
        eq("reconciled_applied_no_resend",recover("job-b","approval-u","confirmed_applied",2),"succeeded")
        eq("reconciled_applied_not_claimable",claim("worker-b","lease-b",3),None)
        enqueue("job-c","non_idempotent");claim("worker-a","lease-c",3)
        eq("non_idempotent_expired_review",db(call("expire","job-c","lease-c","worker-a",at(123))),"review_required")
        bad("approval_cross_job_reuse_rejected",call("recover","job-c","approval-u","confirmed_not_applied",at(124)),"approval_reused")
        eq("confirmed_not_applied_recovery",recover("job-c","approval-v","confirmed_not_applied",124),"pending")
        claim("worker-b","lease-d",124)
        eq("confirmed_unapplied_success",finish("job-c","lease-d","worker-b",125,"success",None,None),"succeeded")
        reset()
        enqueue("job-rate","idempotent_write");claim("worker-a","lease-a",0)
        eq("rate_limit_retry",finish("job-rate","lease-a","worker-a",1,err="rate_limited",outcome="unknown",delay=600),"retry_wait")
        eq("rate_limit_delay_not_early",claim("worker-a","lease-b",600),None)
        eq("rate_limit_delay_due",claim("worker-a","lease-b",601)["attempt"],2)
        eq("idempotent_expiry_retry",db(call("expire","job-rate","lease-b","worker-a",at(721))),"retry_wait")
        eq("expiry_exact_replay",db(call("expire","job-rate","lease-b","worker-a",at(721))),"duplicate")
        eq("expiry_not_early",claim("worker-a","lease-c",1020),None)
        claim("worker-a","lease-c",1021)
        eq("authentication_failure_dead_letter",finish("job-rate","lease-c","worker-a",1022,err="auth"),"dead_letter")
        reset()
        for i in range(4):enqueue("parallel-"+str(i))
        stage="parallel claims"
        with ThreadPoolExecutor(max_workers=8) as pool:
            claimed=list(pool.map(lambda i:claim("worker-"+str(i),"lease-"+str(i),0),range(8)))
        got=[r for r in claimed if r is not None]
        test("concurrent_workers_unique_claims",lambda:len(got)==4 and len({r["jobId"] for r in got})==4 and len({r["leaseId"] for r in got})==4)
        eq("concurrent_claims_persist",counts(),"4,4,0")
        stage="concurrent completion"
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda x:finish(x["jobId"],x["leaseId"],x["worker"],1,"success",None,None),got))
        eq("parallel_completion",results,["succeeded"]*4)
        eq("parallel_terminal_reconciliation",db("SELECT count(*) FROM retry_lab.job WHERE state='succeeded';"),"4")
        reset()
        enqueue("job-a");enqueue("job-b")
        stage="held row skip locking"
        hold=subprocess.Popen(["docker","exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres"],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            hold.stdin.write(b"SET application_name='retry-lock-holder'; BEGIN; SELECT job_id FROM retry_lab.job WHERE job_id='job-a' FOR UPDATE; SELECT pg_sleep(8); ROLLBACK;\n")
            hold.stdin.close()
            for _ in range(50):
                if db("SELECT count(*) FROM pg_stat_activity WHERE application_name='retry-lock-holder' AND wait_event='PgSleep';")=="1":break
                time.sleep(.1)
            else:raise RuntimeError("lock holder did not become ready")
            test("locked_oldest_job_skipped",lambda:claim("worker-a","lease-a",0)["jobId"]=="job-b")
        finally:
            if hold.wait(timeout=20)!=0:raise RuntimeError("lock holder failed")
        test("released_oldest_job_claimable",lambda:claim("worker-b","lease-b",0)["jobId"]=="job-a")
        eq("skip_locked_attempt_reconciliation",counts(),"2,2,0")
        reset()
        enqueue("job-a");claim("worker-a","lease-a",0)
        stage="competing settlement"
        def settle_race(i):
            return db(call("finish","job-a","lease-a","worker-a",at(1),"success" if i==0 else "failure",None if i==0 else "permanent",None if i==0 else "not_applied",0),ok=False)
        with ThreadPoolExecutor(max_workers=2) as pool: rr=list(pool.map(settle_race,range(2)))
        test("competing_settlement_single_commit",lambda:sum(x.returncode==0 for x in rr)==1 and sum(x.returncode!=0 for x in rr)==1)
        test("competing_settlement_persisted_once",lambda:db("SELECT count(*) FROM retry_lab.attempt_log WHERE finished_at IS NOT NULL;")=="1" and row("job-a")["state"] in ("succeeded","dead_letter"))
        reset()
        enqueue("job-a");enqueue("job-b")
        stage="same token race"
        def race(i):return db(call("claim","worker-"+str(i),"lease-race",at(0)),ok=False)
        with ThreadPoolExecutor(max_workers=2) as pool: rr=list(pool.map(race,range(2)))
        test("contested_fencing_token_one_commit",lambda:sum(r.returncode==0 for r in rr)==1 and sum(r.returncode!=0 for r in rr)==1)
        eq("contested_token_no_partial_claim",counts(),"2,1,0")
        eq("contested_token_one_pending",db("SELECT count(*) FROM retry_lab.job WHERE state='pending';"),"1")
        reset()
        enqueue("job-a")
        stage="rollback rehearsal"
        db("BEGIN;"+call("claim","worker-a","lease-a",at(0))+"ROLLBACK;")
        eq("transaction_rollback_claim",counts(),"1,0,0")
        eq("rollback_leaves_due_job",row("job-a")["state"],"pending")
        claim("worker-a","lease-a",0)
        db("BEGIN;"+call("finish","job-a","lease-a","worker-a",at(1),"failure","permanent","not_applied",0)+"ROLLBACK;")
        eq("transaction_rollback_dead_letter",counts(),"1,1,0")
        eq("rollback_leaves_valid_lease",row("job-a")["state"],"leased")
        finish("job-a","lease-a","worker-a",1,err="permanent")
        stage="restart rehearsal";docker("restart",name);ready()
        eq("restart_persists_job_attempt_dead_letter",counts(),"1,1,1")
        eq("restart_persists_terminal_status",row("job-a")["state"],"dead_letter")
        eq("restart_settlement_replay_noop",finish("job-a","lease-a","worker-a",1,err="permanent"),"duplicate")
        eq("restart_recovery",recover("job-a","approval-a","confirmed_not_applied",2),"pending")
        eq("restart_recovery_history_preserved",counts(),"1,1,1")
        assert len(checks)==73
        report.update(status="passed",passed=len(checks),expected=73,checks=checks)
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=73,checks=checks)
    finally:
        report["cleanup_success"]=docker("rm","-f","-v",name,ok=False).returncode==0
        report["elapsed_seconds"]=round(time.monotonic()-start,1)
        report["limitations"]="Explicit fictional clock; administrator-only database reference; no native n8n, live queue, provider idempotency, authenticated approvals, production RBAC/TLS or security acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
