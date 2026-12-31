"""Private durable notification, escalation and acknowledgement fixture."""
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
EXPECTED=44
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
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"durable incident notification and acknowledgement fixture","production_changes":False,"external_effects":0,"postgres_image":PG}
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
        for role in ("monitor","reporter"):
            roles[role]=secrets.token_hex(32);sql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+roles[role]+"\';")
        sql((ROOT/"examples/runtime-observability/schema.sql").read_text())
        def role_query(role,q):
            return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS",name,"psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_"+role,"-d","postgres"],input=q.encode(),capture_output=True,timeout=8,env={**os.environ,"PGPASSWORD":roles[role],"PGOPTIONS":"-c statement_timeout=2500"})
        def scalar(role,q):
            r=role_query(role,q)
            if r.returncode:raise RuntimeError("operational query failed")
            return r.stdout.decode().strip()
        for role in ("notifier","sink","responder"):
            roles[role]=secrets.token_hex(32);sql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '"+roles[role]+"';")
        sql((ROOT/"examples/runtime-incident-notifications/schema.sql").read_text())
        def poll():return json.loads(scalar("monitor","SELECT rate_lab.poll_incidents();"))
        def escalate():return int(scalar("monitor","SELECT rate_lab.enqueue_escalations();"))
        def claim():
            v=scalar("notifier","SELECT rate_lab.claim_notification();")
            return json.loads(v) if v else None
        def receive(j):return scalar("sink","SELECT rate_lab.receive_notification('"+j["leaseToken"]+"');")
        def finish(j,outcome="success"):return scalar("notifier","SELECT rate_lab.finish_notification('"+j["leaseToken"]+"','"+outcome+"');")
        def ack(kind,gen):return scalar("responder","SELECT rate_lab.ack_incident('"+kind+"',"+str(gen)+");")
        def history():return json.loads(scalar("reporter","SELECT COALESCE(json_agg(x ORDER BY created_at,kind,generation,event),'[]') FROM rate_lab.notification_history x;"))
        def acks():return json.loads(scalar("reporter","SELECT COALESCE(json_agg(x ORDER BY acknowledged_at,kind,generation),'[]') FROM rate_lab.ack_history x;"))
        def row(kind,gen,event):return next(x for x in history() if (x["kind"],x["generation"],x["event"])==(kind,gen,event))
        def deliver(j):return receive(j)=="received" and finish(j)=="delivered"
        def is_job(j,kind,gen,event,attempt=1):return (j["kind"],j["generation"],j["event"],j["attempt"])==(kind,gen,event,attempt)
        def denied(role,q):return role_query(role,q).returncode!=0
        check("private_network",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none")
        check("empty_queue",lambda:claim() is None and escalate()==0 and history()==[] and acks()==[])
        check("role_separation",lambda:denied("notifier","SELECT rate_lab.receive_notification(NULL);") and denied("sink","SELECT rate_lab.claim_notification();") and denied("responder","SELECT rate_lab.enqueue_escalations();") and denied("monitor","SELECT rate_lab.ack_incident('dead_letter',1);"))
        check("no_direct_mutation_or_raw_access",lambda:all(denied(r,"DELETE FROM rate_lab.notification;") and denied(r,"SELECT * FROM rate_lab.notification_receipt;") for r in ("notifier","sink","responder","monitor","reporter")))
        with tempfile.TemporaryDirectory(prefix="incident-notifications-") as d:
            a=start(str(Path(d)/"a"))
            def req(event,source="crm"):return request(a[-1],keys,event,source=source)
            check("accepted_event",lambda:req("first")==OK)
            j=w1.claim()
            check("dead_letter_event",lambda:w1.finish(j,"permanent")=="dead")
            # Inject enqueue failure; incident transition and generation must roll back.
            sql("CREATE FUNCTION rate_lab.fail_notice() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fixture enqueue failure'; END $$; CREATE TRIGGER fail_notice BEFORE INSERT ON rate_lab.notification FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_notice();")
            check("enqueue_failure_rolls_back_incident",lambda:denied("monitor","SELECT rate_lab.poll_incidents();") and sql("SELECT count(*) FROM rate_lab.alert_transition;")=="0" and sql("SELECT generation FROM rate_lab.incident WHERE kind='dead_letter';")=="0" and history()==[])
            sql("DROP TRIGGER fail_notice ON rate_lab.notification; DROP FUNCTION rate_lab.fail_notice();")
            check("atomic_open_enqueue",lambda:poll()["opened"]==1 and len(history())==1 and row("dead_letter",1,"opened")["state"]=="pending")
            check("repeat_poll_no_duplicate",lambda:poll()["opened"]==0 and len(history())==1)
            check("ack_before_confirmation_denied",lambda:ack("dead_letter",1)=="unconfirmed" and acks()==[])
            def race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(lambda _:claim(),range(2)))
            jobs=race();first=next(x for x in jobs if x is not None)
            check("concurrent_dispatch_single_claim",lambda:sum(x is not None for x in jobs)==1 and is_job(first,"dead_letter",1,"opened"))
            check("cannot_confirm_without_receipt",lambda:finish(first)=="unconfirmed")
            check("destination_accepts_once",lambda:receive(first)=="received" and receive(first)=="duplicate" and row("dead_letter",1,"opened")["received_at"]==NOW)
            advance(NOW+4)
            check("escalation_not_early",lambda:escalate()==0)
            advance(NOW+5)
            check("expired_lease_fenced",lambda:finish(first)=="stale" and receive(first)=="stale")
            second=claim()
            check("lost_ack_recovery_stable_id_new_lease",lambda:is_job(second,"dead_letter",1,"opened",2) and second["noticeId"]==first["noticeId"] and second["leaseToken"]!=first["leaseToken"] and receive(second)=="duplicate" and finish(second)=="delivered")
            def ack_race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return sorted(pool.map(lambda _:ack("dead_letter",1),range(2)))
            check("concurrent_ack_once",lambda:ack_race()==["acknowledged","already_acknowledged"] and len(acks())==1)
            check("ack_suppresses_escalation_at_deadline",lambda:escalate()==0)
            rid=scalar("requester","SELECT rate_lab.request_review('crm','first','replay','dependency_recovered');")
            check("review_replay_resolves_incident",lambda:scalar("approver","SELECT rate_lab.decide_review('"+rid+"','approved');")=="approved" and scalar("executor","SELECT rate_lab.execute_review('"+rid+"');")=="replayed" and poll()["resolved"]==1)
            j=w1.claim()
            check("recovered_business_event",lambda:w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered")
            check("resolution_enqueued_once",lambda:poll()["resolved"]==0 and len(history())==2 and deliver(claim()) and row("dead_letter",1,"resolved")["state"]=="delivered")
            check("resolved_incident_not_ackable",lambda:ack("dead_letter",1)=="stale")
            check("second_dead_letter_reopens_generation",lambda:req("second","seo")==OK and w2.finish(w2.claim(),"permanent")=="dead" and poll()["opened"]==1 and row("dead_letter",2,"opened")["state"]=="pending")
            check("prior_ack_not_inherited",lambda:ack("dead_letter",1)=="stale" and len(acks())==1)
            third=claim()
            check("transient_retry_backoff",lambda:is_job(third,"dead_letter",2,"opened") and finish(third,"transient")=="pending" and claim() is None)
            advance(NOW+6)
            check("before_retry_deadline",lambda:claim() is None)
            advance(NOW+7)
            fourth=claim()
            check("retry_same_notice",lambda:is_job(fourth,"dead_letter",2,"opened",2) and fourth["noticeId"]==third["noticeId"] and finish(fourth,"transient")=="pending")
            advance(NOW+10)
            def escalation_race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return sorted(pool.map(lambda _:escalate(),range(2)))
            check("concurrent_escalation_once_at_deadline",lambda:escalation_race()==[0,1] and escalate()==0 and row("dead_letter",2,"escalated")["state"]=="pending")
            esc=claim()
            check("escalation_can_deliver_while_primary_retries",lambda:is_job(esc,"dead_letter",2,"escalated") and deliver(esc))
            check("escalation_confirmation_allows_ack",lambda:ack("dead_letter",2)=="acknowledged" and len(acks())==2)
            advance(NOW+11)
            last=claim()
            check("third_failure_terminal",lambda:is_job(last,"dead_letter",2,"opened",3) and finish(last,"transient")=="dead" and claim() is None)
            check("terminal_failure_not_false_confirmation",lambda:row("dead_letter",2,"opened")["confirmed_at"] is None and row("dead_letter",2,"opened")["received_at"] is None)
            advance(NOW+16)
            check("overdue_independent_incident",lambda:poll()["opened"]==1 and row("overdue_unresolved",1,"opened")["state"]=="pending")
            over=claim()
            check("other_incident_primary_delivered",lambda:is_job(over,"overdue_unresolved",1,"opened") and deliver(over))
            advance(NOW+25)
            check("other_escalation_not_early",lambda:escalate()==0)
            advance(NOW+26)
            check("other_escalation_at_deadline",lambda:escalate()==1 and escalate()==0)
            check("escalation_delivery_is_distinct",lambda:deliver(claim()) and len(history())==6)
            check("reporter_sanitized_history",lambda:all(set(x)=={"kind","generation","event","created_at","state","attempts","confirmed_at","received_at"} for x in history()) and all(set(x)=={"kind","generation","acknowledged_at"} for x in acks()))
            final=history();final_ack=acks()
            check("exact_final_states",lambda:{(x["kind"],x["generation"],x["event"],x["state"]) for x in final}=={("dead_letter",1,"opened","delivered"),("dead_letter",1,"resolved","delivered"),("dead_letter",2,"opened","dead"),("dead_letter",2,"escalated","delivered"),("overdue_unresolved",1,"opened","delivered"),("overdue_unresolved",1,"escalated","delivered")})
            check("exact_destination_receipt_count",lambda:sql("SELECT count(*) FROM rate_lab.notification_receipt;")=="5")
            advance(NOW+25)
            check("backward_clock_fails_closed",lambda:denied("monitor","SELECT rate_lab.enqueue_escalations();") and denied("notifier","SELECT rate_lab.claim_notification();") and history()==final)
            advance(NOW+26)
            assert docker("stop",name).returncode==0
            check("database_outage_fails_closed",lambda:denied("notifier","SELECT rate_lab.claim_notification();") and denied("responder","SELECT rate_lab.ack_incident('dead_letter',2);"))
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("restart_preserves_history_and_dedup",lambda:history()==final and acks()==final_ack and claim() is None and escalate()==0)
            report["notification_history"]=history();report["acknowledgements"]=acks()
            end(a)
        check("temporary_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=EXPECTED,notification_count=6,fixture_receipts=5,terminal_failures=1,acknowledgements_count=2,external_notifications=0)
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
