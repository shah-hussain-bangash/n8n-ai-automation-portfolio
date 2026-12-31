"""Actual PostgreSQL outbox and two independent worker sessions; no external effects."""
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
EXPECTED=40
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
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"transactional outbox and fenced worker recovery","production_changes":False,"external_effects":0,"postgres_image":PG}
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
        check("network_isolated",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none")
        check("producer_cannot_claim",lambda:client.query("SELECT rate_lab.claim();").returncode!=0)
        check("worker_cannot_receive",lambda:w1.query("SELECT rate_lab.receive('crm','x','"+("a"*64)+"');").returncode!=0)
        check("worker_cannot_read_or_write_tables",lambda:w1.query("SELECT * FROM rate_lab.outbox;").returncode!=0 and w2.query("UPDATE rate_lab.outbox SET state='delivered';").returncode!=0)
        def rows():return json.loads(sql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM (SELECT source,event_id,state,attempts,available_at,lease_until FROM rate_lab.outbox) x;"))
        def row(event):return next(x for x in rows() if x["event_id"]==event)
        def effects():return json.loads(sql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM rate_lab.fixture_effect x;"))
        def expect_state(event,state,attempt):return row(event)["state"]==state and row(event)["attempts"]==attempt
        def full_snapshot():return snapshot()+"|"+json.dumps(rows(),sort_keys=True)+"|"+sql("SELECT last_seen FROM rate_lab.worker_clock;")
        check("empty_worker_claim",lambda:w1.claim() is None)
        with tempfile.TemporaryDirectory(prefix="outbox-fixture-") as d:
            a=start(str(Path(d)/"a"))
            def req(event,source="crm",**kw):return request(a[-1],keys,event,source=source,**kw)
            DUP=(409,"event_already_received",None)
            check("receipt_and_outbox_created_atomically",lambda:req("ack-loss")==OK and count()==1 and len(rows())==1 and expect_state("ack-loss","pending",0))
            check("producer_replay_does_not_enqueue",lambda:req("ack-loss")==DUP and count()==1 and len(rows())==1)
            sql("CREATE FUNCTION rate_lab.fail_enqueue() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.event_id='fail-enqueue' THEN RAISE EXCEPTION 'fixture enqueue failed'; END IF; RETURN NEW; END $$; CREATE TRIGGER fail_enqueue BEFORE INSERT ON rate_lab.outbox FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_enqueue();")
            before=full_snapshot()
            check("outbox_failure_rolls_back_receipt_and_quota",lambda:req("fail-enqueue")== (503,"receipt_store_unavailable",None) and full_snapshot()==before)
            sql("DROP TRIGGER fail_enqueue ON rate_lab.outbox; DROP FUNCTION rate_lab.fail_enqueue();")
            def claim_race():
                nonlocal job
                with cf.ThreadPoolExecutor(max_workers=2) as pool:claims=list(pool.map(lambda w:w.claim(),[w1,w2]))
                actual=[x for x in claims if x is not None]
                if len(actual)!=1:return False
                job=actual[0]
                return job["eventId"]=="ack-loss" and job["attempt"]==1 and job["leaseUntil"]==NOW+5 and expect_state("ack-loss","leased",1)
            job=None
            check("two_competing_claims_single_lease",claim_race)
            check("cannot_finish_without_confirmed_effect",lambda:w2.finish(job,"success")=="unconfirmed" and expect_state("ack-loss","leased",1))
            check("first_effect_committed",lambda:w1.apply(job)=="applied" and len(effects())==1)
            check("same_lease_sink_replay_deduplicated",lambda:w2.apply(job)=="duplicate" and len(effects())==1)
            advance(NOW+4)
            check("unexpired_lease_not_reclaimed",lambda:w2.claim() is None)
            advance(NOW+5)
            second=w2.claim()
            check("expired_lease_reclaimed_fenced",lambda:second["eventId"]=="ack-loss" and second["attempt"]==2 and second["token"]!=job["token"])
            check("stale_worker_cannot_apply_or_finish",lambda:w1.apply(job)=="stale" and w1.finish(job,"success")=="stale" and expect_state("ack-loss","leased",2))
            check("lost_ack_recovery_effect_deduplicated",lambda:w2.apply(second)=="duplicate" and len(effects())==1)
            check("new_lease_can_confirm_delivery",lambda:w2.finish(second,"success")=="delivered" and expect_state("ack-loss","delivered",2))
            check("delivered_event_never_reclaimed",lambda:w1.claim() is None and w2.finish(second,"success")=="stale")
            advance(NOW+10)
            check("retry_event_enqueued",lambda:req("retry","seo")==OK and len(rows())==2)
            j=w1.claim()
            check("transient_failure_schedules_retry",lambda:j["eventId"]=="retry" and w1.finish(j,"transient")=="pending" and row("retry")["available_at"]==NOW+12)
            advance(NOW+11)
            check("retry_not_before_backoff",lambda:w2.claim() is None)
            advance(NOW+12);j=w2.claim()
            check("second_attempt_after_backoff",lambda:j["attempt"]==2 and w2.finish(j,"transient")=="pending" and row("retry")["available_at"]==NOW+16)
            advance(NOW+16);j=w1.claim()
            check("third_attempt_reaches_dead_letter",lambda:j["attempt"]==3 and w1.finish(j,"transient")=="dead" and expect_state("retry","dead",3) and len(effects())==1)
            check("dead_event_never_reclaimed",lambda:w2.claim() is None)
            advance(NOW+20)
            check("permanent_event_enqueued",lambda:req("permanent","support")==OK)
            j=w2.claim()
            check("permanent_failure_dead_without_retry",lambda:j["eventId"]=="permanent" and w2.finish(j,"permanent")=="dead" and expect_state("permanent","dead",1))
            check("crash_event_enqueued",lambda:req("crash","crm")==OK)
            j=w1.claim()
            advance(NOW+25);j2=w2.claim()
            advance(NOW+30);j3=w1.claim()
            check("abandoned_lease_attempts_bounded",lambda:[j["attempt"],j2["attempt"],j3["attempt"]]==[1,2,3] and len({j["token"],j2["token"],j3["token"]})==3)
            advance(NOW+35)
            check("final_expired_lease_dead_letters",lambda:w2.claim() is None and expect_state("crash","dead",3) and w1.finish(j3,"success")=="stale")
            advance(NOW+34);before=full_snapshot()
            check("backward_worker_clock_fails_closed",lambda:w1.query("SELECT rate_lab.claim();").returncode!=0 and full_snapshot()==before)
            advance(NOW+40)
            check("restart_event_enqueued",lambda:req("restart","seo")==OK)
            j=w2.claim()
            check("restart_effect_applied",lambda:j["eventId"]=="restart" and w2.apply(j)=="applied" and len(effects())==2)
            before=full_snapshot();prior_effects=effects()
            assert docker("stop",name).returncode==0
            check("outage_worker_fails_closed",lambda:w1.query("SELECT rate_lab.claim();").returncode!=0)
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("restart_preserves_outbox_and_effects",lambda:full_snapshot()==before and effects()==prior_effects)
            advance(NOW+45);recovered=w1.claim()
            check("restart_reclaims_expired_lease",lambda:recovered["eventId"]=="restart" and recovered["attempt"]==2 and recovered["token"]!=j["token"])
            check("restart_sink_replay_no_extra_effect",lambda:w1.apply(recovered)=="duplicate" and w1.finish(recovered,"success")=="delivered" and len(effects())==2)
            expected=[{"source":"crm","event_id":"ack-loss","digest":hashlib.sha256(raw("ack-loss")).hexdigest()},{"source":"seo","event_id":"restart","digest":hashlib.sha256(raw("restart","seo")).hexdigest()}]
            check("exact_sink_effects_reconciled",lambda:effects()==expected)
            check("exact_final_outbox_states",lambda:count()==5 and len(rows())==5 and {x["event_id"]:(x["state"],x["attempts"]) for x in rows()}=={"ack-loss":("delivered",2),"retry":("dead",3),"permanent":("dead",1),"crash":("dead",3),"restart":("delivered",2)})
            check("no_orphan_receipts_or_outbox_rows",lambda:sql("SELECT count(*) FROM rate_lab.receipt r FULL JOIN rate_lab.outbox o USING(source,event_id) WHERE r.source IS NULL OR o.source IS NULL;")=="0")
            report["final_outbox"]=rows();report["fixture_effects"]=effects()
            end(a)
        check("temporary_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=EXPECTED,receipt_count=5,delivered=2,dead_lettered=3,fixture_effect_count=2,external_dispatches=0)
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
