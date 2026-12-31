"""Private dead-letter approval, replay and reconciliation transaction tests."""
import concurrent.futures as cf
import hashlib,http.client,json,multiprocessing as mp,os,secrets,sqlite3,subprocess,tempfile,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"examples"/p) for p in ("runtime-webhook-ingress","runtime-rate-limit","runtime-distributed-rate","runtime-distributed-idempotency","runtime-transactional-outbox")]
from gateway import ROUTE,signature
from adapter import AtomicServer,PostgresReceiptStore
from worker import FixtureWorker
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
NOW=1798632000
EXPECTED=48
OK=(202,"fixture_received",None)
def limited(n):return (429,"rate_limited",str(n))
def docker(*args,data=None,env=None,timeout=30):
    return subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
def worker(path,keys,container,password,ready,stop):
    srv=AtomicServer(PostgresReceiptStore(container,password),keys,clock=lambda:NOW,slots=16)
    srv.timeout=.1
    ready.put((os.getpid(),srv.server_address))
    try:
        while not stop.is_set():srv.handle_request()
    finally:
        deadline=time.monotonic()+10
        while srv.metrics()[0] and time.monotonic()<deadline:time.sleep(.01)
        srv.server_close()
        assert srv.metrics()[0]==0
def raw(event,source="crm",text="Fictional input."):
    return json.dumps({"fixtureOnly":True,"source":source,"id":event,"kind":"plain_text","text":text}).encode()
def request(address,keys,event,source="crm",kid="a",bad=False,text="Fictional input."):
    body=raw(event,source,text)
    key=secrets.token_bytes(32) if bad else keys[source,kid]
    h={"Content-Type":"application/json","X-Source":source,"X-Key-Id":kid,"X-Event-Id":event,"X-Timestamp":str(NOW),"X-Signature":signature(key,source,kid,event,str(NOW),body)}
    c=http.client.HTTPConnection(*address,timeout=12)
    try:
        c.request("POST",ROUTE,body,h);r=c.getresponse();v=json.loads(r.read())
        assert r.getheader("Content-Type")=="application/json" and r.getheader("Cache-Control")=="no-store"
        assert set(v)=={"status","dispatchEnabled","productionValidated"} and not v["dispatchEnabled"] and not v["productionValidated"]
        return r.status,v["status"],r.getheader("Retry-After")
    finally:c.close()
def main():
    os.umask(0o077);name="distributed-rate-"+secrets.token_hex(6);password=secrets.token_hex(32);admin=secrets.token_hex(32)
    keys={(s,k):secrets.token_bytes(32) for s,k in [("crm","a"),("crm","b"),("seo","a"),("support","a")]}
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"dead-letter separate approval and controlled replay audit","production_changes":False,"external_effects":0,"postgres_image":PG}
    def check(label,fn):
        nonlocal stage
        stage=label;assert fn();checks.append(label)
    def sql(q):
        r=docker("exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=q.encode())
        if r.returncode:raise RuntimeError("fixture SQL failed")
        return r.stdout.decode().strip()
    def start(path):
        ready=ctx.Queue();stop=ctx.Event();p=ctx.Process(target=worker,args=(path,keys,name,password,ready,stop))
        p.start();workers.append((p,stop,ready));pid,address=ready.get(timeout=10)
        return p,stop,ready,pid,address
    def end(w):
        p,stop,ready=w[:3];stop.set();p.join(15)
        if p.is_alive():p.terminate();p.join(5)
        ready.close();assert p.exitcode==0
        workers.remove((p,stop,ready))
    def count():return int(sql("SELECT count(*) FROM rate_lab.receipt;"))
    def ledger():return json.loads(sql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM rate_lab.receipt x;"))
    def snapshot():return sql("SELECT json_build_array((SELECT last_seen FROM rate_lab.policy),(SELECT COALESCE(json_agg(x ORDER BY source,admitted_at),'[]') FROM rate_lab.admission x),(SELECT COALESCE(json_agg(y ORDER BY source,event_id),'[]') FROM rate_lab.receipt y));")
    def tally():return sql("SELECT count(*) FROM rate_lab.admission;")
    def advance(t):sql("UPDATE rate_lab.policy SET fixture_clock="+str(t)+" WHERE id=1;")
    try:
        r=docker("run","-d","--pull","never","--network","none","--name",name,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD","-e","POSTGRES_INITDB_ARGS",PG,env={**os.environ,"POSTGRES_PASSWORD":admin,"POSTGRES_INITDB_ARGS":"--auth-host=scram-sha-256"})
        if r.returncode:raise RuntimeError("container startup failed")
        for _ in range(60):
            if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        sql("SET password_encryption='scram-sha-256'; CREATE ROLE fixture_rate LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '"+password+"';")
        sql((ROOT/"examples/runtime-distributed-rate/schema.sql").read_text())
        sql((ROOT/"examples/runtime-distributed-idempotency/schema.sql").read_text())
        client=PostgresReceiptStore(name,password)
        wp=secrets.token_hex(32)
        sql("CREATE ROLE fixture_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+wp+"\';")
        sql((ROOT/"examples/runtime-transactional-outbox/schema.sql").read_text())
        w1=FixtureWorker(name,wp);w2=FixtureWorker(name,wp)
        roles={r:secrets.token_hex(32) for r in ("requester","approver","executor","auditor")}
        for role,pw in roles.items():sql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+pw+"\';")
        sql((ROOT/"examples/runtime-dead-letter-review/schema.sql").read_text())
        def role_query(role,q):
            return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS",name,"psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_"+role,"-d","postgres"],input=q.encode(),capture_output=True,timeout=8,env={**os.environ,"PGPASSWORD":roles[role],"PGOPTIONS":"-c statement_timeout=2500"})
        def scalar(role,q):
            r=role_query(role,q)
            if r.returncode:raise RuntimeError("review operation failed")
            return r.stdout.decode().strip()
        def ask(event,source="crm",action="replay",reason="dependency_recovered"):
            return "SELECT rate_lab.request_review('"+source+"','"+event+"','"+action+"','"+reason+"');"
        def decision(rid,d="approved"):return "SELECT rate_lab.decide_review('"+rid+"','"+d+"');"
        def execute(rid):return "SELECT rate_lab.execute_review('"+rid+"');"
        def audit():
            return json.loads(scalar("auditor","SELECT COALESCE(json_agg(x ORDER BY seq),'[]') FROM rate_lab.review_history x;"))
        def rows():return json.loads(sql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM (SELECT source,event_id,state,attempts,replay_count,available_at,lease_until FROM rate_lab.outbox) x;"))
        def row(event):return next(x for x in rows() if x["event_id"]==event)
        def effects():return json.loads(sql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM rate_lab.fixture_effect x;"))
        def state(event,expected,attempt,replays=0):
            r=row(event);return (r["state"],r["attempts"],r["replay_count"])==(expected,attempt,replays)
        check("no_external_network",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none")
        check("auditor_empty_history",lambda:audit()==[])
        check("requester_cannot_approve_or_execute",lambda:role_query("requester",decision("00000000-0000-4000-8000-000000000000")).returncode!=0 and role_query("requester",execute("00000000-0000-4000-8000-000000000000")).returncode!=0)
        check("approver_cannot_request_or_execute",lambda:role_query("approver",ask("fake")).returncode!=0 and role_query("approver",execute("00000000-0000-4000-8000-000000000000")).returncode!=0)
        check("executor_cannot_request_or_approve",lambda:role_query("executor",ask("fake")).returncode!=0 and role_query("executor",decision("00000000-0000-4000-8000-000000000000")).returncode!=0)
        check("operator_table_mutation_denied",lambda:all(role_query(r,"UPDATE rate_lab.outbox SET state='pending';").returncode!=0 for r in roles))
        check("audit_table_mutation_denied",lambda:all(role_query(r,"DELETE FROM rate_lab.review_audit;").returncode!=0 for r in roles))
        check("worker_cannot_authorize_review",lambda:w1.query(ask("fake")).returncode!=0 and w2.query(execute("00000000-0000-4000-8000-000000000000")).returncode!=0)
        with tempfile.TemporaryDirectory(prefix="dead-letter-review-") as d:
            a=start(str(Path(d)/"a"))
            def req(event,source="crm"):return request(a[-1],keys,event,source=source)
            def dead(event,source="crm",applied=False):
                if req(event,source)!=OK:return False
                job=w1.claim()
                if job["eventId"]!=event:return False
                if applied and w1.apply(job)!="applied":return False
                return w1.finish(job,"permanent")=="dead" and state(event,"dead",1)
            check("dead_letter_created",lambda:dead("replay"))
            check("invalid_reason_not_recorded",lambda:role_query("requester",ask("replay",reason="fake")).returncode!=0 and audit()==[])
            check("reconcile_without_effect_rejected",lambda:role_query("requester",ask("replay",action="reconcile",reason="verified_receipt")).returncode!=0)
            rid=scalar("requester",ask("replay"))
            check("request_preserves_dead_state",lambda:state("replay","dead",1) and len(audit())==1)
            check("duplicate_review_request_rejected",lambda:role_query("requester",ask("replay")).returncode!=0 and len(audit())==1)
            check("execution_without_approval_denied",lambda:scalar("executor",execute(rid))=="not_approved" and state("replay","dead",1))
            check("separate_approval_preserves_dead_state",lambda:scalar("approver",decision(rid))=="approved" and state("replay","dead",1))
            check("approval_cannot_be_replaced",lambda:scalar("approver",decision(rid,"rejected"))=="already_decided")
            def execute_race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(lambda _:scalar("executor",execute(rid)),range(2)))
                return sorted(out)==["already_used","replayed"] and state("replay","pending",0,1)
            check("concurrent_execute_exactly_one_replay",execute_race)
            check("replay_does_not_create_receipt_or_outbox",lambda:count()==1 and len(rows())==1 and not effects())
            job=w2.claim()
            check("approved_replay_new_lease_and_delivery",lambda:job["eventId"]=="replay" and job["attempt"]==1 and w2.apply(job)=="applied" and w2.finish(job,"success")=="delivered" and state("replay","delivered",1,1))
            check("consumed_approval_never_reused",lambda:scalar("executor",execute(rid))=="already_used" and len(effects())==1)
            advance(NOW+10)
            check("denied_event_dead",lambda:dead("denied","seo"))
            denied=scalar("requester",ask("denied","seo"))
            check("rejection_is_terminal",lambda:scalar("approver",decision(denied,"rejected"))=="rejected" and scalar("executor",execute(denied))=="not_approved" and state("denied","dead",1))
            check("rejected_review_cannot_be_reopened",lambda:scalar("approver",decision(denied))=="already_decided")
            check("expiry_event_dead",lambda:dead("expired","support"))
            expired=scalar("requester",ask("expired","support"))
            check("approval_before_expiry",lambda:scalar("approver",decision(expired))=="approved")
            advance(NOW+20)
            check("expired_approval_cannot_execute",lambda:scalar("executor",execute(expired))=="expired" and state("expired","dead",1))
            check("expired_approval_not_reusable",lambda:scalar("executor",execute(expired))=="not_approved")
            check("unapproved_event_dead",lambda:dead("unapproved","seo"))
            unapproved=scalar("requester",ask("unapproved","seo"))
            advance(NOW+30)
            check("late_approval_expires_request",lambda:scalar("approver",decision(unapproved))=="expired" and state("unapproved","dead",1))
            check("confirmed_effect_dead_letter_created",lambda:dead("confirmed","support",True) and len(effects())==2)
            check("confirmed_effect_blocks_replay",lambda:role_query("requester",ask("confirmed","support")).returncode!=0 and state("confirmed","dead",1))
            reconcile=scalar("requester",ask("confirmed","support","reconcile","verified_receipt"))
            check("reconcile_requires_approval",lambda:scalar("executor",execute(reconcile))=="not_approved" and scalar("approver",decision(reconcile))=="approved")
            check("reconcile_marks_delivered_without_repeat_effect",lambda:scalar("executor",execute(reconcile))=="reconciled" and state("confirmed","delivered",1) and len(effects())==2)
            advance(NOW+40)
            check("second_dead_event_created",lambda:dead("redead"))
            r2=scalar("requester",ask("redead"))
            check("second_review_approved_and_executed",lambda:scalar("approver",decision(r2))=="approved" and scalar("executor",execute(r2))=="replayed")
            job=w1.claim()
            check("replayed_event_can_dead_letter_again",lambda:job["eventId"]=="redead" and w1.finish(job,"permanent")=="dead" and state("redead","dead",1,1))
            check("lifetime_replay_cap_prevents_second_review",lambda:role_query("requester",ask("redead")).returncode!=0 and scalar("executor",execute(r2))=="already_used")
            check("already_delivered_event_cannot_be_reviewed",lambda:role_query("requester",ask("confirmed","support","reconcile","verified_receipt")).returncode!=0)
            # An owner-only test trigger forces the audit insert to fail during execute.
            advance(NOW+50)
            check("rollback_event_created",lambda:dead("rollback","crm"))
            r3=scalar("requester",ask("rollback"))
            check("rollback_review_approved",lambda:scalar("approver",decision(r3))=="approved")
            sql("CREATE FUNCTION rate_lab.fail_review_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.event='replayed' THEN RAISE EXCEPTION 'fixture audit failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER fail_review_audit BEFORE INSERT ON rate_lab.review_audit FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_review_audit();")
            before=audit()
            check("audit_failure_rolls_back_replay_and_approval_consumption",lambda:role_query("executor",execute(r3)).returncode!=0 and state("rollback","dead",1) and audit()==before and sql("SELECT state FROM rate_lab.review_request WHERE id='"+r3+"';")=="approved")
            sql("DROP TRIGGER fail_review_audit ON rate_lab.review_audit; DROP FUNCTION rate_lab.fail_review_audit();")
            check("retry_after_audit_rollback_executes_once",lambda:scalar("executor",execute(r3))=="replayed" and state("rollback","pending",0,1))
            job=w2.claim()
            check("rollback_replay_delivered",lambda:job["eventId"]=="rollback" and w2.apply(job)=="applied" and w2.finish(job,"success")=="delivered")
            expected={"replay":["requested","approved","replayed"],"denied":["requested","rejected"],"expired":["requested","approved","expired"],"unapproved":["requested","expired"],"confirmed":["requested","approved","reconciled"],"redead":["requested","approved","replayed"],"rollback":["requested","approved","replayed"]}
            def exact_audit():
                history=audit()
                return len(history)==19 and all([r["event"] for r in history if r["event_id"]==k]==v for k,v in expected.items()) and all(r["actor"]==("fixture_requester" if r["event"]=="requested" else "fixture_approver" if r["event"] in ("approved","rejected") or (r["event"]=="expired" and r["event_id"]=="unapproved") else "fixture_executor") for r in history) and all(r["prior_attempts"]==1 for r in history) and all(set(r)=={"seq","source","event_id","action","reason","event","actor","happened_at","prior_attempts"} for r in history)
            check("exact_operational_audit_history_and_actor_roles",exact_audit)
            before=audit();before_rows=rows()
            assert docker("stop",name).returncode==0
            check("database_outage_fails_closed",lambda:role_query("executor",execute(rid)).returncode!=0)
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("restart_preserves_audit_and_replay_state",lambda:audit()==before and rows()==before_rows and scalar("executor",execute(rid))=="already_used")
            check("exact_final_states_and_effects",lambda:count()==7 and len(rows())==7 and {r["event_id"]:r["state"] for r in rows()}=={"replay":"delivered","denied":"dead","expired":"dead","unapproved":"dead","confirmed":"delivered","redead":"dead","rollback":"delivered"} and {r["event_id"] for r in effects()}=={"replay","confirmed","rollback"})
            report["final_outbox"]=rows();report["review_audit"]=audit();report["fixture_effects"]=effects()
            end(a)
        check("temporary_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=EXPECTED,audit_entries=19,reviews=7,controlled_replays=3,reconciled=1,destination_effects=3)
        assert len(checks)==EXPECTED
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),checks=checks,expected=EXPECTED)
    finally:
        cleanup=True
        for p,stop,ready in workers:
            stop.set();p.join(5)
            if p.is_alive():p.terminate();p.join(5)
            cleanup=not p.is_alive() and cleanup;ready.close()
        if docker("inspect",name).returncode==0:cleanup=docker("rm","-f","-v",name).returncode==0 and cleanup
        report["cleanup_success"]=cleanup
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
