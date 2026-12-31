"""Private operational metrics and deduplicated incident lifecycle tests."""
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
EXPECTED=39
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
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"central operational metrics and deduplicated incident transitions","production_changes":False,"external_effects":0,"postgres_image":PG}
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
        def metrics():return json.loads(scalar("reporter","SELECT rate_lab.ops_snapshot();"))
        def poll():return json.loads(scalar("monitor","SELECT rate_lab.poll_incidents();"))
        def alerts():return json.loads(scalar("reporter","SELECT COALESCE(json_agg(x ORDER BY happened_at,kind,generation,event),'[]') FROM rate_lab.operational_alerts x;"))
        def transitions(opened,resolved):
            q=poll()
            return q["opened"]==opened and q["resolved"]==resolved and q["externalDispatch"] is False
        def m(**expected):
            values=metrics()["scopes"]["all"]
            return all(values[k]==v for k,v in expected.items())
        check("no_external_network",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none")
        check("empty_denominator_is_unknown_not_healthy",lambda:m(accepted=0,slaEligible=0,slaOnTime=0,slaBasisPoints=None))
        check("empty_snapshot_no_alert",lambda:transitions(0,0) and alerts()==[])
        check("reporter_cannot_poll_or_mutate",lambda:role_query("reporter","SELECT rate_lab.poll_incidents();").returncode!=0 and role_query("reporter","UPDATE rate_lab.incident SET active=false;").returncode!=0)
        check("monitor_cannot_mutate_receipts_or_incidents",lambda:role_query("monitor","UPDATE rate_lab.outbox SET state='delivered';").returncode!=0 and role_query("monitor","DELETE FROM rate_lab.alert_transition;").returncode!=0)
        check("worker_cannot_poll_incidents",lambda:w1.query("SELECT rate_lab.poll_incidents();").returncode!=0)
        check("reporter_cannot_read_raw_receipt_or_audit",lambda:role_query("reporter","SELECT * FROM rate_lab.receipt;").returncode!=0 and role_query("reporter","SELECT * FROM rate_lab.review_audit;").returncode!=0)
        with tempfile.TemporaryDirectory(prefix="ops-metrics-") as d:
            a=start(str(Path(d)/"a"))
            def req(event,source="crm"):return request(a[-1],keys,event,source=source)
            check("new_event_pending_not_sla_eligible",lambda:req("fast")==OK and m(accepted=1,pending=1,slaEligible=0,slaBasisPoints=None))
            j=w1.claim()
            check("leased_event_not_yet_stale",lambda:j["eventId"]=="fast" and m(leased=1,staleLeases=0))
            advance(NOW+3)
            check("confirmed_delivery_on_time",lambda:w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered" and m(delivered=1,slaEligible=1,slaOnTime=1,slaBreaches=0,slaBasisPoints=10000))
            check("delivery_timestamp_written",lambda:sql("SELECT delivered_at FROM rate_lab.outbox WHERE event_id='fast';")==str(NOW+3))
            check("second_event_pending",lambda:req("slow","seo")==OK and m(accepted=2,pending=1,slaEligible=1))
            advance(NOW+13)
            check("exact_deadline_not_yet_overdue",lambda:m(overdueUnresolved=0,slaEligible=1) and transitions(0,0))
            advance(NOW+14)
            check("overdue_unresolved_breach",lambda:m(overdueUnresolved=1,slaEligible=2,slaOnTime=1,slaBreaches=1,slaBasisPoints=5000))
            def race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:poll(),range(2)))
                return sorted(x["opened"] for x in r)==[0,1] and all(x["resolved"]==0 for x in r) and len(alerts())==1
            check("concurrent_poll_single_open_alert",race)
            check("repeated_poll_deduplicated",lambda:transitions(0,0) and len(alerts())==1)
            j=w1.claim()
            advance(NOW+19)
            check("stale_lease_detected",lambda:m(staleLeases=1,overdueUnresolved=1) and transitions(1,0))
            j=w2.claim()
            check("reclaim_clears_stale_lease",lambda:j["eventId"]=="slow" and j["attempt"]==2 and transitions(0,1))
            check("dead_letter_opens_separate_incident",lambda:w2.finish(j,"permanent")=="dead" and m(dead=1) and transitions(1,0))
            rid=scalar("requester","SELECT rate_lab.request_review('seo','slow','replay','dependency_recovered');")
            check("pending_review_count",lambda:metrics()["pendingReviews"]==1 and metrics()["expiredReviews"]==0)
            check("approved_replay_resolves_dead_incident",lambda:scalar("approver","SELECT rate_lab.decide_review('"+rid+"','approved');")=="approved" and scalar("executor","SELECT rate_lab.execute_review('"+rid+"');")=="replayed" and transitions(0,1) and m(pending=1,dead=0,overdueUnresolved=1))
            advance(NOW+20);j=w1.claim()
            check("late_delivery_resolves_overdue_incident",lambda:j["eventId"]=="slow" and w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered" and transitions(0,1) and m(delivered=2,overdueUnresolved=0,slaBreaches=1,slaBasisPoints=5000))
            check("late_confirmation_timestamp_preserved",lambda:sql("SELECT delivered_at FROM rate_lab.outbox WHERE event_id='slow';")==str(NOW+20))
            check("new_dead_letter_reopens_incident",lambda:req("expired","support")==OK and (lambda x:w2.finish(x,"permanent")=="dead")(w2.claim()) and transitions(1,0))
            r2=scalar("requester","SELECT rate_lab.request_review('support','expired','replay','dependency_recovered');")
            advance(NOW+30)
            check("expired_review_alert_at_boundary",lambda:metrics()["expiredReviews"]==1 and metrics()["pendingReviews"]==0 and transitions(1,0))
            check("expired_review_deduplicated",lambda:transitions(0,0))
            check("expired_review_transition_resolves_alert",lambda:scalar("approver","SELECT rate_lab.decide_review('"+r2+"','approved');")=="expired" and transitions(0,1))
            check("fourth_fresh_event",lambda:req("boundary","crm")==OK and m(accepted=4,pending=1,slaEligible=2))
            advance(NOW+31)
            check("overdue_incident_reopens_generation",lambda:m(overdueUnresolved=1,slaEligible=3,slaBreaches=2) and transitions(1,0))
            advance(NOW+40);j=w1.claim()
            check("delivery_exactly_at_sla_is_on_time",lambda:j["eventId"]=="boundary" and w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered" and m(accepted=4,delivered=3,dead=1,slaEligible=4,slaOnTime=2,slaBreaches=2,slaBasisPoints=5000))
            check("per_source_metrics_reconcile_global",lambda:(lambda x:all(sum(x[s][k] for s in ("crm","seo","support"))==x["all"][k] for k in ("accepted","pending","leased","dead","delivered","overdueUnresolved","slaEligible","slaOnTime","slaBreaches")))(metrics()["scopes"]))
            check("fixed_scope_and_no_sensitive_fields",lambda:set(metrics())=={"asOf","slaSeconds","scopes","expiredReviews","pendingReviews"} and set(metrics()["scopes"])=={"all","crm","seo","support"} and all(set(x)=={"kind","generation","event","happened_at","observed_count"} for x in alerts()))
            expected={("overdue_unresolved",1,"opened"),("overdue_unresolved",1,"resolved"),("overdue_unresolved",2,"opened"),("stale_lease",1,"opened"),("stale_lease",1,"resolved"),("dead_letter",1,"opened"),("dead_letter",1,"resolved"),("dead_letter",2,"opened"),("expired_review",1,"opened"),("expired_review",1,"resolved")}
            check("exact_alert_lifecycle_no_duplicates",lambda:len(alerts())==10 and {(x["kind"],x["generation"],x["event"]) for x in alerts()}==expected)
            check("exact_active_incidents",lambda:sql("SELECT string_agg(kind,',' ORDER BY kind) FROM rate_lab.incident WHERE active;")=="dead_letter,overdue_unresolved")
            check("snapshot_does_not_create_alerts",lambda:len(alerts())==10 and bool(metrics()) and len(alerts())==10)
            advance(NOW+39)
            before=alerts()
            check("backward_clock_rejected_no_new_alert",lambda:role_query("monitor","SELECT rate_lab.poll_incidents();").returncode!=0 and alerts()==before)
            advance(NOW+40)
            final_metrics=metrics();final_alerts=alerts()
            assert docker("stop",name).returncode==0
            check("database_outage_is_not_healthy_snapshot",lambda:role_query("reporter","SELECT rate_lab.ops_snapshot();").returncode!=0 and role_query("monitor","SELECT rate_lab.poll_incidents();").returncode!=0)
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("restart_preserves_metrics_and_alert_dedup",lambda:metrics()==final_metrics and alerts()==final_alerts and transitions(0,0))
            report["metrics"]=metrics();report["alert_transitions"]=alerts()
            end(a)
        check("temporary_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=EXPECTED,alert_transition_count=10,open_incidents=2,accepted=4,confirmed=3,sla_eligible=4,sla_on_time=2,external_notifications=0)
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
