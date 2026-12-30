"""Controlled private client; native webhook receipts are independently checked by host SQL."""
import concurrent.futures as cf
import hashlib,http.client,json,secrets,socket,sqlite3,sys,tempfile,threading,time
from pathlib import Path
from contextlib import contextmanager
from adapter import RateConnectedServer,RateStore,DeliveryStore,NativeForwarder
from gateway import ROUTE,signature
NOW=1798632000
KEYS={(s,k):secrets.token_bytes(32) for s,k in [("crm","a"),("crm","b"),("seo","a"),("support","a")]}
checks=[];stage="startup";calls=[];accepted=[];lock=threading.Lock()
def check(name,fn):
    global stage
    stage=name;assert fn();checks.append(name)
class Clock:
    value=NOW
    def __call__(self):return self.value
def wait_for(fn):
    end=time.monotonic()+5
    while not fn():
        if time.monotonic()>end:raise AssertionError("condition timed out")
        time.sleep(.01)
def raw(event,source):
    return json.dumps({"fixtureOnly":True,"source":source,"id":event,"kind":"plain_text","text":"Fictional enquiry."},separators=(",",":")).encode()
def meta(event,source="crm"):
    return {"fixtureOnly":True,"source":source,"eventId":event,"bodySha256":hashlib.sha256(raw(event,source)).hexdigest()}
def request(s,c,event,source="crm",kid="a",bad=False):
    data=raw(event,source);ts=str(c())
    key=secrets.token_bytes(32) if bad else KEYS[source,kid]
    h={"Content-Type":"application/json","X-Source":source,"X-Key-Id":kid,"X-Event-Id":event,"X-Timestamp":ts,"X-Signature":signature(key,source,kid,event,ts,data)}
    conn=http.client.HTTPConnection(*s.server_address,timeout=25)
    try:
        conn.request("POST",ROUTE,data,h);r=conn.getresponse();out=json.loads(r.read())
        assert r.getheader("Cache-Control")=="no-store" and r.getheader("Content-Type")=="application/json"
        assert set(out)=={"status","dispatchEnabled","productionValidated"} and out["dispatchEnabled"] is False and out["productionValidated"] is False
        result=r.status,out["status"],r.getheader("Retry-After")
        if result==OK:
            with lock:accepted.append(meta(event,source))
        return result
    finally:conn.close()
OK=(202,"fixture_forwarded",None)
def throttle(n):return (429,"rate_limited",str(n))
def main():
    global stage
    config=json.load(sys.stdin);native=NativeForwarder(config["server"],config["secret"])
    report={"scope":"native rate admission and downstream receipt integrity"}
    def forward(payload):
        assert set(payload)=={"fixtureOnly","source","eventId","bodySha256"}
        with lock:calls.append(payload)
        return native(payload)
    @contextmanager
    def lab(path,c,slots=16):
        r=RateStore(path/"rate.sqlite",c);d=DeliveryStore(path/"delivery.sqlite")
        s=RateConnectedServer(d,KEYS,r,forward,c,slots)
        t=threading.Thread(target=lambda:s.serve_forever(poll_interval=.02),daemon=True);t.start()
        try:yield s,r,d
        finally:
            s.shutdown();s.server_close();t.join(5)
            wait_for(lambda:s.metrics()[0]==0)
            assert not t.is_alive()
    try:
        stage="native webhook readiness"
        for _ in range(50):
            try:
                status,_=native.request(meta("direct-unauth"),header=False)
                if status in (401,403):break
            except (OSError,http.client.HTTPException):pass
            time.sleep(1)
        else:raise RuntimeError("native webhook unavailable")
        check("direct_native_missing_auth_rejected",lambda:status in (401,403))
        check("direct_native_wrong_auth_rejected",lambda:native.request(meta("direct-wrong"),wrong=True)[0] in (401,403))
        with tempfile.TemporaryDirectory(prefix="native-rate-") as folder:
            p=Path(folder);c=Clock()
            with lab(p,c) as (s,r,d):
                check("loopback_gateway",lambda:s.server_address[0]=="127.0.0.1")
                check("bad_signature_no_quota_or_forward",lambda:request(s,c,"bad",bad=True)==(401,"authentication_rejected",None) and not r.rows() and not calls)
                check("first_admission_native_ack",lambda:request(s,c,"one")==OK and len(calls)==1)
                check("replay_charges_budget_without_forward",lambda:request(s,c,"one")== (409,"event_already_received",None) and len(calls)==1 and len(r.rows())==2)
                check("rotated_key_same_source_admission",lambda:request(s,c,"two",kid="b")==OK and len(calls)==2)
                check("source_limit_no_forward_or_receipt",lambda:request(s,c,"blocked-crm")==throttle(10) and len(calls)==2 and len(d.rows())==2)
                check("other_source_admitted",lambda:request(s,c,"seo-one","seo")==OK)
                check("second_other_source_admitted",lambda:request(s,c,"seo-two","seo")==OK)
                check("third_source_admitted",lambda:request(s,c,"support-one","support")==OK)
                check("global_limit_no_forward_or_receipt",lambda:request(s,c,"blocked-support","support")==throttle(10) and len(calls)==5 and len(d.rows())==5 and len(r.rows())==6)
                c.value=NOW+9
                check("rolling_window_retry_hint",lambda:request(s,c,"blocked-crm")==throttle(1) and len(calls)==5)
                c.value=NOW+10
                def race():
                    with cf.ThreadPoolExecutor(max_workers=6) as pool:
                        outcomes=list(pool.map(lambda i:request(s,c,"race-"+str(i)),range(6)))
                    return outcomes.count(OK)==3 and outcomes.count(throttle(10))==3 and len(calls)==8 and len(d.rows())==8 and len(r.rows())==3
                check("concurrent_principal_exact_three_native_forwards",race)
                def mixed():
                    with cf.ThreadPoolExecutor(max_workers=6) as pool:
                        outcomes=list(pool.map(lambda i:request(s,c,"mix-"+str(i),"seo" if i%2 else "support"),range(6)))
                    return outcomes.count(OK)==3 and outcomes.count(throttle(10))==3 and len(calls)==11 and len(d.rows())==11 and len(r.rows())==6
                check("concurrent_global_exact_three_native_forwards",mixed)
            with lab(p,c) as (s,r,d):
                check("restart_preserves_global_limit",lambda:request(s,c,"restart","support")==throttle(10) and len(calls)==11)
                c.value=NOW+20
                check("expiry_after_restart_native_ack",lambda:request(s,c,"restart","support")==OK and len(calls)==12)
            with lab(p,c,slots=2) as (s,r,d):
                sockets=[]
                try:
                    for _ in range(2):sockets.append(socket.create_connection(s.server_address,timeout=2))
                    wait_for(lambda:s.metrics()[0]==2)
                    def overloaded():
                        with socket.create_connection(s.server_address,timeout=2) as sock:
                            response=http.client.HTTPResponse(sock);response.begin()
                            return response.status==503 and response.getheader("Retry-After")=="1" and json.loads(response.read())["status"]=="overloaded" and s.metrics()==(2,2,1) and len(calls)==12 and len(d.rows())==12 and len(r.rows())==1
                    check("worker_saturation_no_native_forward",overloaded)
                finally:
                    for sock in sockets:sock.close()
                wait_for(lambda:s.metrics()[0]==0)
                check("overload_recovery_native_ack",lambda:request(s,c,"recovered")==OK and len(calls)==13)
                with sqlite3.connect(p/"rate.sqlite") as db:
                    db.execute("BEGIN IMMEDIATE")
                    check("locked_limiter_fails_closed",lambda:request(s,c,"locked","seo")== (503,"rate_store_unavailable",None) and len(calls)==13 and len(d.rows())==13)
                    db.rollback()
                check("limiter_recovery_native_ack",lambda:request(s,c,"locked","seo")==OK and len(calls)==14)
                c.value=NOW+19
                check("clock_rollback_no_forward",lambda:request(s,c,"rollback")== (503,"rate_store_unavailable",None) and len(calls)==14)
                expected=sorted((v["source"],v["eventId"],v["bodySha256"],"acknowledged",1) for v in accepted)
                check("exact_gateway_state_one_attempt",lambda:d.rows()==expected and len(expected)==14)
                check("exact_forward_set_matches_accepted",lambda:sorted(calls,key=lambda x:(x["source"],x["eventId"]))==sorted(accepted,key=lambda x:(x["source"],x["eventId"])) and len(calls)==14)
                check("no_raw_body_in_gateway_state",lambda:b"Fictional enquiry." not in (p/"delivery.sqlite").read_bytes() and b"Fictional enquiry." not in (p/"rate.sqlite").read_bytes())
        check("temporary_gateway_state_cleaned",lambda:not Path(folder).exists())
        report.update(status="passed",passed=len(checks),expected=26,checks=checks,forward_attempts=len(calls),gateway_acknowledged=len(accepted),expected_native_receipts=[{k:v for k,v in q.items() if k!="fixtureOnly"} for q in sorted(accepted,key=lambda x:(x["source"],x["eventId"]))])
        assert len(checks)==26
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,checks=checks,passed=len(checks),expected=26)
    print(json.dumps(report,indent=2))
    if report["status"]!="passed":raise SystemExit(1)
if __name__=="__main__":main()
