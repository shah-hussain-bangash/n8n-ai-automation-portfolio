"""Actual loopback HTTP and SQLite replay tests; fixture only, no network outside localhost."""
import concurrent.futures,hashlib,hmac,http.client,json,secrets,sqlite3,stat,tempfile,threading,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"examples/runtime-webhook-ingress"))
from gateway import FixtureServer,ReplayStore,ROUTE,MAX_BODY,signature

NOW=1798632000
KEYS={("crm","key-a"):secrets.token_bytes(32),("crm","key-b"):secrets.token_bytes(32),("seo","key-a"):secrets.token_bytes(32)}
checks=[];assertions=0;counter_lock=threading.Lock()
def eq(a,b):
    global assertions
    assert a==b,(a,b)
    with counter_lock:assertions+=1
def check(name,fn):
    fn();checks.append(name)
def body(event="event-1",source="crm",text="Fictional enquiry."):
    return json.dumps({"fixtureOnly":True,"id":event,"kind":"plain_text","source":source,"text":text},ensure_ascii=False,separators=(",",":")).encode()
def headers(raw,event="event-1",source="crm",kid="key-a",ts=NOW,key=None):
    key=KEYS[(source,kid)] if key is None else key
    ts=str(ts)
    return {"Content-Type":"application/json","Content-Length":str(len(raw)),"X-Source":source,"X-Key-Id":kid,"X-Event-Id":event,"X-Timestamp":ts,"X-Signature":signature(key,source,kid,event,ts,raw)}
def send(server,raw,headers,method="POST",route=ROUTE,extra=()):
    conn=http.client.HTTPConnection(*server.server_address,timeout=8)
    try:
        conn.putrequest(method,route)
        for k,v in headers.items():conn.putheader(k,v)
        for k,v in extra:conn.putheader(k,v)
        conn.endheaders(raw)
        r=conn.getresponse();data=r.read()
        eq(r.getheader("Content-Type"),"application/json");eq(r.getheader("Cache-Control"),"no-store")
        parsed=json.loads(data)
        eq(set(parsed),{"status","dispatchEnabled","productionValidated"});eq(parsed["dispatchEnabled"],False);eq(parsed["productionValidated"],False)
        eq(b"CANARY_PRIVATE_STRING" in data,False)
        return r.status,parsed["status"]
    finally:conn.close()
def expect(server,raw,h,status,reason,**kwargs):eq(send(server,raw,h,**kwargs),(status,reason))
def start(store):
    server=FixtureServer(store,KEYS,clock=lambda:NOW)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    return server,thread
def stop(server,thread):server.shutdown();server.server_close();thread.join(5);assert not thread.is_alive()
def main():
    with tempfile.TemporaryDirectory(prefix="fixture-ingress-") as d:
        path=Path(d)/"state.sqlite";store=ReplayStore(path)
        srv,thread=start(store)
        b=body();h=headers(b)
        try:
            check("loopback_only",lambda:eq(srv.server_address[0],"127.0.0.1"))
            check("private_receipt_file",lambda:eq(stat.S_IMODE(path.stat().st_mode),0o600))
            check("independent_hmac_reference",lambda:eq(signature(KEYS[("crm","key-a")],"crm","key-a","event-1",str(NOW),b),"v1="+hmac.digest(KEYS[("crm","key-a")],b"v1\nPOST\n/fixture/webhook\ncrm\nkey-a\nevent-1\n"+str(NOW).encode()+b"\n"+b,"sha256").hex()))
            check("valid_signed_raw_body",lambda:expect(srv,b,h,202,"fixture_received"))
            check("exact_replay",lambda:expect(srv,b,h,409,"event_already_received"))
            bb=body(text="Different fictional enquiry.")
            check("conflicting_replay",lambda:expect(srv,bb,headers(bb),409,"event_already_received"))
            check("key_rotation_same_replay_scope",lambda:expect(srv,b,headers(b,kid="key-b"),409,"event_already_received"))
            s=body(source="seo")
            check("separate_authenticated_source_scope",lambda:expect(srv,s,headers(s,source="seo"),202,"fixture_received"))
            check("wrong_method",lambda:expect(srv,b,h,405,"method_not_allowed",method="PUT"))
            check("wrong_route",lambda:expect(srv,b,h,404,"route_not_found",route="/fixture/other"))
            check("query_route_rejected",lambda:expect(srv,b,h,404,"route_not_found",route=ROUTE+"?fixture=yes"))
            check("missing_content_length",lambda:expect(srv,b,{k:v for k,v in h.items() if k!="Content-Length"},400,"invalid_length"))
            check("duplicate_content_length",lambda:expect(srv,b,h,400,"invalid_length",extra=(("Content-Length",str(len(b))),)))
            check("invalid_length",lambda:expect(srv,b,{**h,"Content-Length":"invalid"},400,"invalid_length"))
            check("oversize_declared_before_body",lambda:expect(srv,b,{**h,"Content-Length":str(MAX_BODY+1)},413,"body_too_large"))
            check("empty_body",lambda:expect(srv,b"",{**h,"Content-Length":"0"},400,"empty_body"))
            check("transfer_encoding_rejected",lambda:expect(srv,b,h,400,"unsupported_framing",extra=(("Transfer-Encoding","chunked"),)))
            check("content_encoding_rejected",lambda:expect(srv,b,h,400,"unsupported_framing",extra=(("Content-Encoding","gzip"),)))
            check("expect_header_rejected",lambda:expect(srv,b,h,400,"unsupported_framing",extra=(("Expect","100-continue"),)))
            check("wrong_media_type",lambda:expect(srv,b,{**h,"Content-Type":"text/html"},415,"unsupported_content_type"))
            check("duplicate_media_type",lambda:expect(srv,b,h,415,"unsupported_content_type",extra=(("Content-Type","application/json"),)))
            check("missing_signature",lambda:expect(srv,b,{k:v for k,v in h.items() if k!="X-Signature"},401,"authentication_rejected"))
            check("duplicate_signature",lambda:expect(srv,b,h,401,"authentication_rejected",extra=(("X-Signature",h["X-Signature"]),)))
            check("wrong_signature",lambda:expect(srv,b,headers(b,key=secrets.token_bytes(32)),401,"authentication_rejected"))
            check("malformed_signature",lambda:expect(srv,b,{**h,"X-Signature":"invalid"},401,"authentication_rejected"))
            check("unknown_source",lambda:expect(srv,b,{**h,"X-Source":"unknown"},401,"authentication_rejected"))
            check("unknown_key",lambda:expect(srv,b,{**h,"X-Key-Id":"unknown"},401,"authentication_rejected"))
            check("source_header_binding",lambda:expect(srv,b,{**h,"X-Source":"seo"},401,"authentication_rejected"))
            check("key_header_binding",lambda:expect(srv,b,{**h,"X-Key-Id":"key-b"},401,"authentication_rejected"))
            check("event_id_header_binding",lambda:expect(srv,b,{**h,"X-Event-Id":"modified"},401,"authentication_rejected"))
            check("timestamp_header_binding",lambda:expect(srv,b,{**h,"X-Timestamp":str(NOW+1)},401,"authentication_rejected"))
            check("raw_body_binding",lambda:expect(srv,b+b" ",{**h,"Content-Length":str(len(b)+1)},401,"authentication_rejected"))
            check("stale_timestamp",lambda:expect(srv,b,headers(b,ts=NOW-301),401,"authentication_rejected"))
            check("future_timestamp",lambda:expect(srv,b,headers(b,ts=NOW+301),401,"authentication_rejected"))
            check("malformed_timestamp",lambda:expect(srv,b,{**h,"X-Timestamp":"invalid"},401,"authentication_rejected"))
            for label,ts,event in [("past_boundary",NOW-300,"past-boundary"),("future_boundary",NOW+300,"future-boundary")]:
                raw=body(event)
                check(label,lambda:expect(srv,raw,headers(raw,event,ts=ts),202,"fixture_received"))
            raw=body("exact-limit");raw+=b" "*(MAX_BODY-len(raw))
            check("exact_request_size_limit",lambda:expect(srv,raw,headers(raw,"exact-limit"),202,"fixture_received"))
            for label,raw in [
                ("malformed_json",b"{"),
                ("duplicate_json_field",b'{"fixtureOnly":true,"fixtureOnly":true}'),
                ("invalid_utf8",b"\xff"),
                ("nonfinite_json",b'{"number":NaN}'),
                ("wrong_event_body",body("other")),
                ("wrong_source_body",body("invalid","seo")),
                ("markup_body",body("invalid",text="<p>CANARY_PRIVATE_STRING</p>")),
                ("overlong_text",body("invalid",text="a"*513)),
                ("unicode_overlong_text",body("invalid",text="界"*171)),
                ("unknown_fields",body("invalid")[:-1]+b',"private":"CANARY_PRIVATE_STRING"}')]:
                check(label,lambda raw=raw:expect(srv,raw,headers(raw,"invalid"),422,"invalid_payload"))
            raw=body("multi-language",text="طلب استفسار عقاري، يرجى المراجعة.")
            check("multilingual_plain_text",lambda:expect(srv,raw,headers(raw,"multi-language"),202,"fixture_received"))
            raw=body("race-event");hb=headers(raw,"race-event")
            def race():
                with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
                    results=list(pool.map(lambda _:send(srv,raw,hb),range(12)))
                eq(results.count((202,"fixture_received")),1);eq(results.count((409,"event_already_received")),11)
            check("concurrent_duplicate_single_receipt",race)
            check("exact_receipt_count_before_restart",lambda:eq(store.count(),7))
            def storage_privacy():
                with sqlite3.connect(path) as db:
                    eq([r[1] for r in db.execute("PRAGMA table_info(receipt)")],["source","event_id","body_sha256","received_at"])
                    eq(db.execute("SELECT count(*) FROM receipt WHERE length(body_sha256)=64").fetchone()[0],7)
                    eq(db.execute("SELECT body_sha256 FROM receipt WHERE source='crm' AND event_id='event-1'").fetchone()[0],hashlib.sha256(b).hexdigest())
                eq(b"CANARY_PRIVATE_STRING" in path.read_bytes(),False)
                eq(b"Fictional enquiry." in path.read_bytes(),False)
            check("only_receipt_hash_and_metadata_persist",storage_privacy)
        finally:stop(srv,thread)
        reopened=ReplayStore(path);srv,thread=start(reopened)
        try:
            check("replay_rejected_after_restart",lambda:expect(srv,b,h,409,"event_already_received"))
            check("durable_count_after_restart",lambda:eq(reopened.count(),7))
        finally:stop(srv,thread)
        capacity=ReplayStore(Path(d)/"capacity.sqlite",capacity=1);srv,thread=start(capacity)
        try:
            check("capacity_first_receipt",lambda:expect(srv,b,h,202,"fixture_received"))
            raw=body("capacity-next");hc=headers(raw,"capacity-next")
            check("capacity_fails_closed",lambda:expect(srv,raw,hc,503,"receipt_store_capacity"))
            check("capacity_preserves_existing_replay",lambda:expect(srv,b,h,409,"event_already_received"))
            check("capacity_count",lambda:eq(capacity.count(),1))
        finally:stop(srv,thread)
        class Unavailable:
            def claim(self,*args):raise sqlite3.OperationalError("fixture storage unavailable")
        srv,thread=start(Unavailable())
        try:check("storage_failure_fails_closed",lambda:expect(srv,b,h,503,"receipt_store_unavailable"))
        finally:stop(srv,thread)
    assert len(checks)==59 and assertions==442
    print(json.dumps({"scope":"loopback authenticated webhook transport and durable replay fixture","passed":len(checks),"expected":59,"assertions":assertions,"checks":checks,"concurrent_requests":12,"concurrent_accepted":1,"concurrent_rejected":11,"body_limit_bytes":MAX_BODY,"freshness_window_seconds":300,"temporary_state_cleaned":not Path(d).exists(),"production_changes":False,"external_effects":0,"limitations":"Loopback HTTP fixture, no live TLS, public reverse proxy, n8n webhook forwarding, distributed rate limiting, retention policy or production acceptance."},indent=2))
if __name__=="__main__":main()
