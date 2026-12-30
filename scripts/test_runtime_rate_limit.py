"""Controlled localhost tests; no requests to public services."""
import concurrent.futures as cf
import http.client,json,secrets,socket,sqlite3,stat,tempfile,threading,time,sys
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"examples/runtime-webhook-ingress"),str(ROOT/"examples/runtime-rate-limit")]
from gateway import ReplayStore,ROUTE,signature
from limiter import RateStore,LimitedServer,WINDOW,PER_SOURCE,GLOBAL
NOW=1798632000
KEYS={(s,k):secrets.token_bytes(32) for s,k in [("crm","a"),("crm","b"),("seo","a"),("support","a")]}
checks=[];assertions=0;lock=threading.Lock()
def eq(a,b):
    global assertions
    assert a==b,(a,b)
    with lock:assertions+=1
def check(name,fn):
    fn();checks.append(name)
def wait_for(fn):
    end=time.monotonic()+5
    while not fn():
        if time.monotonic()>end:raise AssertionError("condition timed out")
        time.sleep(.01)
class Clock:
    value=NOW
    def __call__(self):return self.value
@contextmanager
def lab(root,clock=None,slots=4):
    clock=clock or Clock()
    rate=RateStore(root/"rate.sqlite",clock)
    receipts=ReplayStore(root/"receipt.sqlite")
    srv=LimitedServer(receipts,KEYS,rate,clock,slots)
    thread=threading.Thread(target=lambda:srv.serve_forever(poll_interval=.02),daemon=True)
    thread.start()
    try:yield srv,clock,rate,receipts
    finally:
        srv.shutdown();srv.server_close();thread.join(5)
        wait_for(lambda:srv.metrics()[0]==0)
        assert not thread.is_alive()
def request(srv,clock,event,source="crm",kid="a",bad=False,malformed=False):
    raw=json.dumps({"fixtureOnly":True,"id":event,"kind":"plain_text","source":source,"text":"Fictional input."}).encode() if not malformed else b"{}"
    ts=str(int(clock()))
    key=secrets.token_bytes(32) if bad else KEYS[source,kid]
    h={"Content-Type":"application/json","X-Source":source,"X-Key-Id":kid,"X-Event-Id":event,"X-Timestamp":ts,"X-Signature":signature(key,source,kid,event,ts,raw)}
    c=http.client.HTTPConnection(*srv.server_address,timeout=5)
    try:
        c.request("POST",ROUTE,raw,h)
        r=c.getresponse();payload=json.loads(r.read())
        eq(r.getheader("Cache-Control"),"no-store")
        eq(r.getheader("Content-Type"),"application/json")
        eq(set(payload),{"status","dispatchEnabled","productionValidated"})
        eq(payload["dispatchEnabled"],False);eq(payload["productionValidated"],False)
        return r.status,payload["status"],r.getheader("Retry-After")
    finally:c.close()
OK=(202,"fixture_received",None)
def limited(n):return (429,"rate_limited",str(n))
def main():
    with tempfile.TemporaryDirectory(prefix="rate-fixture-") as folder:
        root=Path(folder)
        def fresh(name):
            p=root/name;p.mkdir();return p
        p=fresh("rolling");clock=Clock()
        with lab(p,clock) as (s,c,r,d):
            req=lambda event,**kw:request(s,c,event,**kw)
            check("loopback_only",lambda:eq(s.server_address[0],"127.0.0.1"))
            check("private_rate_file",lambda:eq(stat.S_IMODE((p/"rate.sqlite").stat().st_mode),0o600))
            check("invalid_signature_does_not_charge",lambda:eq(req("bad",bad=True),(401,"authentication_rejected",None)))
            check("invalid_payload_does_not_charge",lambda:eq(req("invalid",malformed=True),(422,"invalid_payload",None)))
            check("no_unauthenticated_state",lambda:eq(r.rows(),[]))
            check("first_authenticated_admission",lambda:eq(req("one"),OK))
            c.value+=2
            check("second_authenticated_admission",lambda:eq(req("two"),OK))
            check("key_rotation_shared_budget",lambda:eq(req("three",kid="b"),OK))
            check("per_source_throttle",lambda:eq(req("four"),limited(8)))
            check("throttled_event_not_claimed",lambda:eq(d.count(),3))
            check("different_source_isolated",lambda:eq(req("seo-one",source="seo"),OK))
            check("different_source_second",lambda:eq(req("seo-two",source="seo"),OK))
            check("third_source_admission",lambda:eq(req("support-one",source="support"),OK))
            check("global_throttle",lambda:eq(req("support-two",source="support"),limited(8)))
            check("bounded_admission_state",lambda:eq(len(r.rows()),GLOBAL))
            c.value=NOW+9
            check("no_fixed_boundary_burst",lambda:eq(req("four"),limited(1)))
            c.value=NOW+10
            check("exact_rolling_expiry",lambda:eq(req("four"),OK))
            check("recovered_global_budget_is_consumed",lambda:eq(req("support-two",source="support"),limited(2)))
            check("exact_receipt_count",lambda:eq(d.count(),7))
        with lab(p,clock) as (s,c,r,d):
            check("rate_persists_server_restart",lambda:eq(request(s,c,"restart",source="support"),limited(2)))
            c.value=NOW+12
            check("expiry_after_restart",lambda:eq(request(s,c,"restart",source="support"),OK))
            c.value=NOW+11
            check("backward_clock_fails_closed",lambda:eq(request(s,c,"rollback"),(503,"rate_store_unavailable",None)))
            check("rollback_no_new_receipt",lambda:eq(d.count(),8))
            c.value=NOW+22
            check("clock_recovers",lambda:eq(request(s,c,"recovered"),OK))
            check("expired_rows_pruned",lambda:eq(r.rows(),[("crm",NOW+22)]))
        with lab(fresh("replay")) as (s,c,r,d):
            check("replay_first",lambda:eq(request(s,c,"same"),OK))
            check("valid_replay_consumes_budget",lambda:eq(request(s,c,"same"),(409,"event_already_received",None)))
            check("rotated_replay_consumes_budget",lambda:eq(request(s,c,"same",kid="b"),(409,"event_already_received",None)))
            check("replay_rate_limited",lambda:eq(request(s,c,"same"),limited(10)))
            check("replay_still_one_receipt",lambda:eq(d.count(),1))
        with lab(fresh("race"),slots=16) as (s,c,r,d):
            def race():
                with cf.ThreadPoolExecutor(max_workers=6) as pool:
                    results=list(pool.map(lambda i:request(s,c,"race-"+str(i)),range(6)))
                eq(results.count(OK),3);eq(results.count(limited(10)),3);eq(d.count(),3);eq(len(r.rows()),3)
            check("concurrent_same_principal_atomic",race)
            def mixed():
                with cf.ThreadPoolExecutor(max_workers=6) as pool:
                    results=list(pool.map(lambda i:request(s,c,"mix-"+str(i),source=("seo" if i%2 else "support")),range(6)))
                eq(results.count(OK),3);eq(results.count(limited(10)),3);eq(d.count(),6);eq(len(r.rows()),6)
            check("concurrent_global_atomic",mixed)
        p=fresh("fault")
        with lab(p) as (s,c,r,d):
            with sqlite3.connect(p/"rate.sqlite") as db:
                db.execute("BEGIN IMMEDIATE")
                check("locked_database_fails_closed",lambda:eq(request(s,c,"locked"),(503,"rate_store_unavailable",None)))
                db.rollback()
            check("locked_database_no_receipt",lambda:eq(d.count(),0))
            check("database_recovers",lambda:eq(request(s,c,"locked"),OK))
            (p/"rate.sqlite").rename(p/"removed.sqlite")
            check("missing_database_not_recreated",lambda:eq(request(s,c,"missing"),(503,"rate_store_unavailable",None)))
            check("missing_database_no_receipt",lambda:eq(d.count(),1))
            check("missing_database_path_absent",lambda:eq((p/"rate.sqlite").exists(),False))
        with lab(fresh("overload"),slots=2) as (s,c,r,d):
            sockets=[]
            try:
                for _ in range(2):
                    sockets.append(socket.create_connection(s.server_address,timeout=2))
                wait_for(lambda:s.metrics()[0]==2)
                def overload():
                    with socket.create_connection(s.server_address,timeout=2) as third:
                        response=http.client.HTTPResponse(third);response.begin()
                        eq(response.status,503);eq(response.getheader("Retry-After"),"1")
                        eq(json.loads(response.read())["status"],"overloaded")
                    eq(s.metrics(),(2,2,1));eq(r.rows(),[]);eq(d.count(),0)
                check("overload_rejected_before_body_or_thread",overload)
            finally:
                for sock in sockets:sock.close()
            wait_for(lambda:s.metrics()[0]==0)
            check("connection_slots_recover",lambda:eq(request(s,c,"after"),OK))
            check("peak_concurrency_bounded",lambda:eq(s.metrics()[1:],(2,1)))
            check("only_recovered_request_claimed",lambda:eq(d.count(),1))
    eq(Path(folder).exists(),False)
    assert len(checks)==42 and assertions==239
    print(json.dumps({"scope":"rolling admission and overload loopback fixture","passed":len(checks),"expected":42,"assertions":assertions,"checks":checks,"policy":{"seconds":WINDOW,"per_source":PER_SOURCE,"global":GLOBAL},"overload_slots":2,"concurrent_principal_admitted":3,"concurrent_principal_throttled":3,"concurrent_global_admitted":3,"concurrent_global_throttled":3,"production_changes":False,"external_effects":0,"temporary_state_cleaned":True},indent=2))
if __name__=="__main__":main()
