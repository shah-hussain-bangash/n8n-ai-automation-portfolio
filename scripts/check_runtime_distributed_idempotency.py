"""Two independent gateways with one atomic PostgreSQL quota and receipt transaction."""
import concurrent.futures as cf
import hashlib,http.client,json,multiprocessing as mp,os,secrets,sqlite3,subprocess,tempfile,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"examples"/p) for p in ("runtime-webhook-ingress","runtime-rate-limit","runtime-distributed-rate","runtime-distributed-idempotency")]
from gateway import ROUTE,signature
from adapter import AtomicServer,PostgresReceiptStore
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
NOW=1798632000
EXPECTED=34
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
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"atomic distributed quota and idempotency across independent gateway processes","production_changes":False,"external_effects":0,"postgres_image":PG}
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
        check("no_published_ports_or_network",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none" and not json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["PortBindings"])
        check("only_combined_function_allowed",lambda:sql("SELECT has_function_privilege('fixture_rate','rate_lab.receive(text,text,text)','EXECUTE') AND NOT has_function_privilege('fixture_rate','rate_lab.admit(text)','EXECUTE') AND NOT has_table_privilege('fixture_rate','rate_lab.receipt','INSERT') AND NOT has_table_privilege('fixture_rate','rate_lab.receipt','SELECT');")=="t")
        check("direct_quota_call_denied",lambda:client.query("SELECT rate_lab.admit('crm');").returncode!=0 and tally()=="0")
        check("direct_receipt_write_denied",lambda:client.query("INSERT INTO rate_lab.receipt VALUES('crm','forbidden','"+("a"*64)+"',1798632000);").returncode!=0 and count()==0)
        check("direct_receipt_read_denied",lambda:client.query("SELECT * FROM rate_lab.receipt;").returncode!=0)
        check("invalid_digest_no_mutation",lambda:client.query("SELECT rate_lab.receive('crm','invalid','bad');").returncode!=0 and tally()=="0" and count()==0)
        check("invalid_event_no_mutation",lambda:client.query("SELECT rate_lab.receive('crm','BAD','"+("a"*64)+"');").returncode!=0 and tally()=="0" and count()==0)
        check("unknown_source_no_mutation",lambda:client.query("SELECT rate_lab.receive('unknown','valid','"+("a"*64)+"');").returncode!=0 and tally()=="0" and count()==0)
        with tempfile.TemporaryDirectory(prefix="distributed-idempotency-") as d:
            a=start(str(Path(d)/"a"));b=start(str(Path(d)/"b"))
            expected={}
            DUP=(409,"event_already_received",None)
            UNAVAILABLE=(503,"receipt_store_unavailable",None)
            CAPACITY=(503,"receipt_store_capacity",None)
            def req(w,event,**kw):return request(w[-1],keys,event,**kw)
            def record(event,source="crm",text="Fictional input.",stamp=NOW):
                expected[source,event]={"source":source,"event_id":event,"digest":hashlib.sha256(raw(event,source,text)).hexdigest(),"received_at":stamp}
            def add(w,event,source="crm",text="Fictional input.",stamp=NOW):
                if req(w,event,source=source,text=text)!=OK:return False
                record(event,source,text,stamp)
                return True
            def exact():return ledger()==[expected[k] for k in sorted(expected)]
            check("independent_processes",lambda:a[3]!=b[3] and a[-1]!=b[-1] and a[-1][0]==b[-1][0]=="127.0.0.1")
            check("bad_signature_no_quota_or_receipt",lambda:req(a,"bad",bad=True)==(401,"authentication_rejected",None) and count()==0 and tally()=="0")
            check("first_receipt_atomic",lambda:add(a,"one") and count()==1 and tally()=="1" and exact())
            check("cross_instance_exact_replay",lambda:req(b,"one",kid="b")==DUP and count()==1 and tally()=="2" and exact())
            check("cross_instance_conflicting_replay",lambda:req(b,"one",text="Different fictional input.")==DUP and count()==1 and tally()=="3" and exact())
            check("replays_consume_shared_quota",lambda:req(a,"blocked")==limited(10) and count()==1 and tally()=="3")
            check("same_event_id_other_source",lambda:add(b,"one","seo") and count()==2 and exact())
            check("different_source_receipt",lambda:add(a,"support-one","support") and count()==3)
            check("global_budget_filled",lambda:add(b,"seo-two","seo") and count()==4 and tally()=="6")
            check("global_throttle_no_receipt",lambda:req(b,"blocked-support",source="support")==limited(10) and count()==4 and exact())
            advance(NOW+10)
            def duplicate_race():
                with cf.ThreadPoolExecutor(max_workers=6) as pool:out=list(pool.map(lambda i:req((a,b)[i%2],"race"),range(6)))
                record("race",stamp=NOW+10)
                return out.count(OK)==1 and out.count(DUP)==2 and out.count(limited(10))==3 and count()==5 and tally()=="3" and exact()
            check("six_concurrent_duplicates_one_receipt",duplicate_race)
            advance(NOW+20)
            def conflicting_race():
                texts=["First fictional input.","Second fictional input."]
                with cf.ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(lambda i:req((a,b)[i],"race-conflict",source="seo",text=texts[i]),range(2)))
                if out.count(OK)!=1 or out.count(DUP)!=1:return False
                record("race-conflict","seo",texts[out.index(OK)],NOW+20)
                return count()==6 and tally()=="2" and exact()
            check("concurrent_conflict_preserves_winning_digest",conflicting_race)
            old=a[3];end(a);a=start(str(Path(d)/"a"))
            check("gateway_restart_preserves_replay",lambda:a[3]!=old and req(a,"one")==DUP and count()==6 and tally()=="3" and exact())
            advance(NOW+30)
            sql("CREATE FUNCTION rate_lab.fail_fixture() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.event_id='rollback-fixture' THEN RAISE EXCEPTION 'fixture insert failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER fixture_failure BEFORE INSERT ON rate_lab.receipt FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_fixture();")
            before=snapshot()
            check("failed_insert_rolls_back_quota_clock_and_receipt",lambda:req(b,"rollback-fixture")==UNAVAILABLE and snapshot()==before and exact())
            sql("DROP TRIGGER fixture_failure ON rate_lab.receipt; DROP FUNCTION rate_lab.fail_fixture();")
            check("retry_after_rollback_commits_once",lambda:add(a,"rollback-fixture",stamp=NOW+30) and tally()=="1" and count()==7 and exact())
            # Simulate an application losing the response after an actual committed transaction.
            digest=hashlib.sha256(raw("lost-ack","support")).hexdigest()
            def lost_ack():
                # The psql call is real; deliberately discard its application acknowledgement.
                r=client.query("SELECT rate_lab.receive('support','lost-ack','"+digest+"');")
                if r.returncode or r.stdout.decode().strip()!="accepted":return False
                record("lost-ack","support",stamp=NOW+30)
                return count()==8 and tally()=="2" and exact()
            check("committed_receipt_with_discarded_acknowledgement",lost_ack)
            check("lost_ack_replay_on_other_instance_not_duplicated",lambda:req(b,"lost-ack",source="support")==DUP and count()==8 and tally()=="3" and exact())
            check("capacity_denies_new_receipt_without_overwrite",lambda:req(a,"capacity",source="seo")==CAPACITY and count()==8 and tally()=="4" and exact())
            check("capacity_keeps_existing_duplicate_detection",lambda:req(b,"one")==DUP and count()==8 and tally()=="5" and exact())
            advance(NOW+29);before=snapshot()
            check("backward_clock_fails_closed_without_mutation",lambda:req(a,"rollback-clock")==UNAVAILABLE and snapshot()==before)
            advance(NOW+30)
            before=snapshot()
            stage="stop coordinator"
            assert docker("stop",name).returncode==0
            check("both_gateways_fail_closed_during_database_outage",lambda:req(a,"outage-a")==UNAVAILABLE and req(b,"outage-b")==UNAVAILABLE)
            stage="restart coordinator"
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("coordinator_restart_preserves_exact_state",lambda:snapshot()==before and exact())
            advance(NOW+40)
            check("post_restart_duplicate_remains_duplicate",lambda:req(b,"lost-ack",source="support")==DUP and count()==8 and tally()=="1" and exact())
            check("only_metadata_columns_persisted",lambda:sql("SELECT string_agg(column_name,',' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='rate_lab' AND table_name='receipt';")=="source,event_id,digest,received_at")
            check("final_exact_receipt_set",lambda:count()==8 and exact())
            report["verified_receipts"]=ledger()
            end(a);end(b)
        check("temporary_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=EXPECTED,independent_gateway_processes=2,concurrent_copies=6,concurrent_copy_accepted=1,concurrent_copy_duplicates=2,concurrent_copy_throttled=3,centralized_receipts=8)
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
