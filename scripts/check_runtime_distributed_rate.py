"""Two independent gateway processes; one actual private PostgreSQL quota coordinator."""
import concurrent.futures as cf
import http.client,json,multiprocessing as mp,os,secrets,sqlite3,subprocess,tempfile,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"examples"/p) for p in ("runtime-webhook-ingress","runtime-rate-limit","runtime-distributed-rate")]
from gateway import ReplayStore,ROUTE,signature
from limiter import LimitedServer
from coordinator import PostgresRateStore
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
NOW=1798632000
OK=(202,"fixture_received",None)
def limited(n):return (429,"rate_limited",str(n))
def docker(*args,data=None,env=None,timeout=30):
    return subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
def worker(path,keys,container,password,ready,stop):
    srv=LimitedServer(ReplayStore(path),keys,PostgresRateStore(container,password),clock=lambda:NOW,slots=16)
    srv.timeout=.1
    ready.put((os.getpid(),srv.server_address))
    try:
        while not stop.is_set():srv.handle_request()
    finally:
        deadline=time.monotonic()+10
        while srv.metrics()[0] and time.monotonic()<deadline:time.sleep(.01)
        srv.server_close()
        assert srv.metrics()[0]==0
def request(address,keys,event,source="crm",kid="a",bad=False):
    body=json.dumps({"fixtureOnly":True,"source":source,"id":event,"kind":"plain_text","text":"Fictional input."}).encode()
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
    checks=[];workers=[];stage="startup";ctx=mp.get_context("spawn");report={"scope":"distributed PostgreSQL quota across independent gateway processes","production_changes":False,"external_effects":0,"postgres_image":PG}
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
    def counts(paths):
        return sum(ReplayStore(p).count() for p in paths)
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
        client=PostgresRateStore(name,password)
        check("database_has_no_network_or_published_ports",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none" and not json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["PortBindings"])
        check("restricted_role_can_only_execute_admission",lambda:sql("SELECT has_function_privilege('fixture_rate','rate_lab.admit(text)','EXECUTE') AND NOT has_table_privilege('fixture_rate','rate_lab.policy','UPDATE') AND NOT has_table_privilege('fixture_rate','rate_lab.admission','INSERT') AND NOT has_table_privilege('fixture_rate','rate_lab.admission','SELECT');")=="t")
        check("wrong_database_password_rejected",lambda:PostgresRateStore(name,secrets.token_hex(32)).query("SELECT 1;").returncode!=0)
        check("unprivileged_clock_mutation_rejected",lambda:client.query("UPDATE rate_lab.policy SET fixture_clock=1798632001;").returncode!=0)
        check("unprivileged_direct_insert_rejected",lambda:client.query("INSERT INTO rate_lab.admission VALUES('crm',1798632000);").returncode!=0)
        check("unknown_scope_rejected_without_charge",lambda:client.query("SELECT rate_lab.admit('invalid');").returncode!=0 and tally()=="0")
        with tempfile.TemporaryDirectory(prefix="distributed-rate-") as d:
            paths=[Path(d)/"a.sqlite",Path(d)/"b.sqlite"];a=start(paths[0]);b=start(paths[1])
            def req(w,event,**kw):return request(w[-1],keys,event,**kw)
            check("independent_processes_and_loopback_addresses",lambda:a[3]!=b[3] and a[-1]!=b[-1] and a[-1][0]==b[-1][0]=="127.0.0.1")
            check("unauthenticated_not_charged",lambda:req(a,"bad",bad=True)==(401,"authentication_rejected",None) and tally()=="0")
            check("first_gateway_admitted",lambda:req(a,"one")==OK)
            check("second_gateway_shared_scope",lambda:req(b,"two")==OK)
            check("rotated_key_shared_scope",lambda:req(b,"three",kid="b")==OK and tally()=="3")
            check("first_gateway_throttles",lambda:req(a,"blocked-a")==limited(10))
            check("second_gateway_throttles",lambda:req(b,"blocked-b")==limited(10) and counts(paths)==3)
            check("other_scope_admitted",lambda:req(a,"seo-one",source="seo")==OK and req(b,"seo-two",source="seo")==OK)
            check("third_scope_admitted",lambda:req(b,"support-one",source="support")==OK)
            check("shared_global_limit",lambda:req(a,"global-a",source="support")==limited(10) and req(b,"global-b",source="support")==limited(10) and tally()=="6" and counts(paths)==6)
            advance(NOW+9)
            check("rolling_retry_across_instances",lambda:req(b,"retry")==limited(1))
            advance(NOW+10)
            def race(source_mix=False):
                def job(i):
                    return req((a,b)[i%2],("mix-" if source_mix else "race-")+str(i),source=("seo" if i%2 else "support") if source_mix else "crm")
                with cf.ThreadPoolExecutor(max_workers=6) as pool:out=list(pool.map(job,range(6)))
                return out.count(OK)==3 and out.count(limited(10))==3
            check("concurrent_principal_across_processes",lambda:race() and tally()=="3" and counts(paths)==9)
            check("concurrent_global_across_processes",lambda:race(True) and tally()=="6" and counts(paths)==12)
            old_pid=a[3];end(a);a=start(paths[0])
            check("gateway_restart_preserves_shared_quota",lambda:a[3]!=old_pid and req(a,"restart",source="support")==limited(10) and counts(paths)==12)
            advance(NOW+20)
            check("shared_window_recovery",lambda:req(a,"restart",source="support")==OK and tally()=="1" and counts(paths)==13)
            advance(NOW+19)
            check("backward_coordinator_clock_fails_closed",lambda:req(a,"rollback-a")== (503,"rate_store_unavailable",None) and req(b,"rollback-b")== (503,"rate_store_unavailable",None) and counts(paths)==13 and tally()=="1")
            advance(NOW+20)
            stage="held database lock"
            # A separate owner session holds the policy row; wait for a positive readiness marker.
            holding=subprocess.Popen(["docker","exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                holding.stdin.write(b"SET application_name='fixture-lock-holder';\nBEGIN;\nSELECT id FROM rate_lab.policy FOR UPDATE;\nSELECT pg_sleep(5);\nROLLBACK;\n");holding.stdin.close()
                for _ in range(30):
                    if sql("SELECT count(*) FROM pg_stat_activity WHERE application_name='fixture-lock-holder' AND wait_event='PgSleep';")=="1":break
                    time.sleep(.05)
                else:raise RuntimeError("lock holder not ready")
                check("coordinator_lock_fails_closed",lambda:req(a,"locked")== (503,"rate_store_unavailable",None) and counts(paths)==13)
            finally:holding.wait(timeout=10)
            check("coordinator_lock_recovery",lambda:req(b,"locked")==OK and counts(paths)==14)
            check("coordinator_stores_only_scope_and_time",lambda:sql("SELECT string_agg(column_name,',' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='rate_lab' AND table_name='admission';")=="source,admitted_at")
            # Stop the actual coordinator; both gateways must deny, not fall back to local quota.
            stage="stop coordinator"
            assert docker("stop",name).returncode==0
            check("coordinator_outage_both_gateways_fail_closed",lambda:req(a,"outage-a")== (503,"rate_store_unavailable",None) and req(b,"outage-b")== (503,"rate_store_unavailable",None) and counts(paths)==14)
            stage="restart coordinator"
            assert docker("start",name).returncode==0
            for _ in range(30):
                if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("restart readiness timeout")
            check("coordinator_restart_preserves_ledger",lambda:tally()=="2")
            check("coordinator_restart_recovery",lambda:req(a,"outage-a")==OK and tally()=="3" and counts(paths)==15)
            # Switch to actual server clock after synthetic time cases; reset fixture state as owner.
            sql("TRUNCATE rate_lab.admission; UPDATE rate_lab.policy SET fixture_clock=NULL,last_seen=-1 WHERE id=1;")
            check("database_clock_not_caller_clock",lambda:req(b,"real-clock",source="seo")==OK and sql("SELECT count(*) FROM rate_lab.admission WHERE abs(admitted_at-floor(extract(epoch FROM clock_timestamp()))::bigint)<=5;")=="1")
            check("exact_final_gateway_receipt_count",lambda:counts(paths)==16)
            end(a);end(b)
        check("temporary_gateway_state_cleaned",lambda:not Path(d).exists())
        report.update(status="passed",passed=len(checks),checks=checks,expected=31,independent_gateway_processes=2,concurrent_principal_admitted=3,concurrent_principal_throttled=3,concurrent_global_admitted=3,concurrent_global_throttled=3,gateway_receipts=16)
        assert len(checks)==31
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),checks=checks,expected=31)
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
