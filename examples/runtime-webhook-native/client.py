"""Runs inside disposable private client container; no credentials or raw responses logged."""
import concurrent.futures,hashlib,http.client,json,secrets,sys,tempfile,threading,time
from pathlib import Path
from connected import ConnectedServer,DeliveryStore,NativeForwarder
from gateway import ROUTE,signature
NOW=1798632000
keys={("crm","key-a"):secrets.token_bytes(32),("seo","key-a"):secrets.token_bytes(32)}
checks=[];stage="startup";calls=[];lock=threading.Lock()
def check(name,fn):
    global stage
    stage=name;assert fn();checks.append(name)
def raw(event,source="crm",text="Fictional enquiry."):
    return json.dumps({"fixtureOnly":True,"source":source,"id":event,"kind":"plain_text","text":text},separators=(",",":")).encode()
def meta(event,source="crm",text="Fictional enquiry."):
    return {"fixtureOnly":True,"source":source,"eventId":event,"bodySha256":hashlib.sha256(raw(event,source,text)).hexdigest()}
def request(server,event,source="crm",text="Fictional enquiry.",bad=False,ts=NOW,oversize=False):
    data=raw(event,source,text);kid="key-a";stamp=str(ts)
    sig=signature(secrets.token_bytes(32) if bad else keys[(source,kid)],source,kid,event,stamp,data)
    headers={"Content-Type":"application/json","Content-Length":str(4097 if oversize else len(data)),"X-Source":source,"X-Key-Id":kid,"X-Event-Id":event,"X-Timestamp":stamp,"X-Signature":sig}
    conn=http.client.HTTPConnection(*server.server_address,timeout=25)
    try:
        conn.request("POST",ROUTE,data,headers);r=conn.getresponse();out=json.loads(r.read())
        assert out["dispatchEnabled"] is False and out["productionValidated"] is False
        return r.status,out["status"]
    finally:conn.close()
def main():
    global stage
    config=json.load(sys.stdin);native=NativeForwarder(config["server"],config["secret"])
    result={"scope":"actual native webhook authenticated forwarding and durable deduplication fixture"}
    def forward(payload):
        with lock:calls.append((payload["source"],payload["eventId"]))
        assert set(payload)=={"fixtureOnly","source","eventId","bodySha256"}
        if payload["eventId"]=="unavailable":raise ConnectionError("fixture outage")
        ok=native(payload)
        if payload["eventId"]=="lost-ack":
            assert ok
            raise TimeoutError("simulated lost acknowledgement after actual native response")
        return ok
    def start(store):
        s=ConnectedServer(store,keys,forward,clock=lambda:NOW);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();return s,t
    def stop(s,t):s.shutdown();s.server_close();t.join(5);assert not t.is_alive()
    try:
        stage="native webhook readiness"
        for _ in range(50):
            try:
                status,_=native.request(meta("direct-unauth"),header=False)
                if status in (401,403):break
            except (OSError,http.client.HTTPException):pass
            time.sleep(1)
        else:raise RuntimeError("authenticated webhook unavailable")
        check("native_header_auth_missing_rejected",lambda:status in (401,403))
        check("native_header_auth_wrong_rejected",lambda:native.request(meta("direct-wrong"),wrong=True)[0] in (401,403))
        with tempfile.TemporaryDirectory(prefix="connected-fixture-") as d:
            path=Path(d)/"delivery.sqlite";store=DeliveryStore(path);s,t=start(store)
            try:
                check("gateway_loopback_binding",lambda:s.server_address[0]=="127.0.0.1")
                check("invalid_external_signature_not_forwarded",lambda:request(s,"bad",bad=True)==(401,"authentication_rejected") and not calls)
                check("stale_external_request_not_forwarded",lambda:request(s,"stale",ts=NOW-301)==(401,"authentication_rejected") and not calls)
                check("oversize_external_request_not_forwarded",lambda:request(s,"oversize",oversize=True)==(413,"body_too_large") and not calls)
                check("invalid_external_text_not_forwarded",lambda:request(s,"invalid",text="<p>Fictional</p>")== (422,"invalid_payload") and not calls)
                check("authenticated_event_native_ack",lambda:request(s,"event-one")== (202,"fixture_forwarded") and calls==[("crm","event-one")])
                check("same_event_replay_not_forwarded",lambda:request(s,"event-one")== (409,"event_already_received") and len(calls)==1)
                check("conflicting_replay_not_forwarded",lambda:request(s,"event-one",text="Other fictional enquiry.")== (409,"event_already_received") and len(calls)==1)
                check("independent_source_same_id",lambda:request(s,"event-one",source="seo")== (202,"fixture_forwarded") and len(calls)==2)
                def race():
                    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                        xs=list(pool.map(lambda _:request(s,"race-event"),range(8)))
                    return xs.count((202,"fixture_forwarded"))==1 and xs.count((409,"event_already_received"))==7 and calls.count(("crm","race-event"))==1
                check("eight_concurrent_duplicates_one_forward",race)
                check("ack_lost_requires_review",lambda:request(s,"lost-ack")== (503,"delivery_review_required") and calls.count(("crm","lost-ack"))==1)
                check("lost_ack_replay_never_resent",lambda:request(s,"lost-ack")== (409,"event_already_received") and calls.count(("crm","lost-ack"))==1)
                check("unavailable_requires_review",lambda:request(s,"unavailable")== (503,"delivery_review_required") and calls.count(("crm","unavailable"))==1)
                check("unavailable_replay_never_resent",lambda:request(s,"unavailable")== (409,"event_already_received") and calls.count(("crm","unavailable"))==1)
                expected=[("crm","event-one","acknowledged"),("crm","lost-ack","review_required"),("crm","race-event","acknowledged"),("crm","unavailable","review_required"),("seo","event-one","acknowledged")]
                check("exact_gateway_state_and_one_attempt",lambda:[(r[0],r[1],r[3]) for r in store.rows()]==expected and all(r[4]==1 for r in store.rows()))
            finally:stop(s,t)
            s,t=start(DeliveryStore(path))
            try:check("restart_preserves_replay_and_ambiguous_hold",lambda:request(s,"event-one")[0]==409 and request(s,"lost-ack")[0]==409 and len(calls)==5)
            finally:stop(s,t)
            p=meta("event-one")
            def native_outcome(payload,expected):
                status,out=native.request(payload)
                return status==200 and out=={"result":{"status":expected,"source":payload["source"],"eventId":payload["eventId"],"bodySha256":payload["bodySha256"]}}
            check("native_database_direct_duplicate_no_new_receipt",lambda:native_outcome(p,"duplicate"))
            check("native_database_direct_conflict_no_new_receipt",lambda:native_outcome(meta("event-one",text="Other fictional enquiry."),"conflict"))
            check("native_invalid_metadata_rejected",lambda:native.request({**meta("direct-invalid"),"bodySha256":"bad"})[0]>=400)
            check("gateway_receipt_state_not_raw_body",lambda:b"Fictional enquiry." not in path.read_bytes())
        result.update(status="passed",checks=checks,passed=len(checks),expected=22,forward_attempts=len(calls),gateway_acknowledged=3,gateway_review_required=2,expected_native_receipts=[{"source":s,"eventId":e,"bodySha256":meta(e,s)["bodySha256"]} for s,e in (("crm","event-one"),("crm","lost-ack"),("crm","race-event"),("seo","event-one"))])
        assert len(checks)==22
    except Exception as e:result.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,checks=checks,passed=len(checks),expected=22)
    print(json.dumps(result,indent=2))
    if result["status"]!="passed":raise SystemExit(1)
if __name__=="__main__":main()
