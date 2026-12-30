"""Loopback-only, non-deployable reference for pre-n8n authenticated fixture receipt."""
import hashlib
import hmac
import json
import re
import socket
import sqlite3
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROUTE="/fixture/webhook"
MAX_BODY=4096
WINDOW=300
MAX_RECEIPTS=2048
ID=re.compile(r"[a-z][a-z0-9-]{0,63}")
SIG=re.compile(r"v1=[0-9a-f]{64}")
SOURCES={"crm","seo","support"}

def signature(key,source,key_id,event_id,timestamp,body):
    prefix="\n".join(("v1","POST",ROUTE,source,key_id,event_id,timestamp))+"\n"
    return "v1="+hmac.new(key,prefix.encode("ascii")+body,hashlib.sha256).hexdigest()

def strict_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON field")
        result[key]=value
    return result

def reject_constant(value):raise ValueError("nonfinite JSON number")

def valid_payload(raw,source,event_id):
    try:
        x=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=strict_pairs,parse_constant=reject_constant)
        if type(x) is not dict or set(x)!={"fixtureOnly","id","kind","source","text"}:return False
        if x["fixtureOnly"] is not True or x["id"]!=event_id or x["source"]!=source or x["kind"]!="plain_text":return False
        text=x["text"]
        if type(text) is not str or not text or text!=text.strip() or len(text.encode("utf-8","strict"))>512:return False
        punctuation=" .,!?،؛。！？'’()-–—"
        return all(unicodedata.category(c)[0] in "LMN" or c in punctuation for c in text)
    except (UnicodeError,ValueError,TypeError,RecursionError):return False

class ReplayStore:
    def __init__(self,path,capacity=MAX_RECEIPTS):
        self.path=Path(path);self.capacity=capacity
        if type(capacity) is not int or capacity<1:raise ValueError("invalid capacity")
        # The caller owns a private temporary directory; do not reuse an untrusted path.
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS receipt(source TEXT NOT NULL,event_id TEXT NOT NULL,body_sha256 TEXT NOT NULL,received_at INTEGER NOT NULL,PRIMARY KEY(source,event_id))")
        self.path.chmod(0o600)
    def claim(self,source,event_id,digest,now):
        with sqlite3.connect(self.path,timeout=5) as db:
            db.execute("BEGIN IMMEDIATE")
            existing=db.execute("SELECT body_sha256 FROM receipt WHERE source=? AND event_id=?",(source,event_id)).fetchone()
            if existing:return "duplicate" if hmac.compare_digest(existing[0],digest) else "conflict"
            if db.execute("SELECT count(*) FROM receipt").fetchone()[0]>=self.capacity:return "capacity"
            db.execute("INSERT INTO receipt VALUES(?,?,?,?)",(source,event_id,digest,now))
            return "accepted"
    def count(self):
        with sqlite3.connect(self.path) as db:return db.execute("SELECT count(*) FROM receipt").fetchone()[0]

class FixtureServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,store,keys,clock=time.time):
        if not keys or any(s not in SOURCES or not ID.fullmatch(k) or type(v) is not bytes or len(v)<32 for (s,k),v in keys.items()):
            raise ValueError("invalid fixture keys")
        self.store=store;self.keys=dict(keys);self.clock=clock
        super().__init__(("127.0.0.1",0),FixtureHandler)
    def handle_error(self,request,client_address):
        # No stack traces, raw body, header values, or credentials in fixture logs.
        return

class FixtureHandler(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.0"
    server_version="FixtureIngress"
    sys_version=""
    def setup(self):
        self.request.settimeout(3)
        super().setup()
    def log_message(self,*args):pass
    def response(self,status,reason):
        self.close_connection=True
        payload=json.dumps({"status":reason,"dispatchEnabled":False,"productionValidated":False},separators=(",",":")).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Connection","close")
        self.send_header("Content-Length",str(len(payload)))
        self.end_headers()
        if getattr(self,"command",None)!="HEAD":self.wfile.write(payload)
    def send_error(self,code,message=None,explain=None):
        self.response(code,"request_rejected")
    def do_GET(self):self.response(405,"method_not_allowed")
    do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_HEAD=do_GET
    def one(self,name):
        values=self.headers.get_all(name,[])
        if len(values)!=1:return None
        return values[0]
    def do_POST(self):
        if self.path!=ROUTE:return self.response(404,"route_not_found")
        if any(self.headers.get_all(name,[]) for name in ("Transfer-Encoding","Content-Encoding","Expect")):
            return self.response(400,"unsupported_framing")
        length=self.one("Content-Length")
        if length is None or not re.fullmatch(r"(0|[1-9][0-9]{0,9})",length):
            return self.response(400,"invalid_length")
        n=int(length)
        if n>MAX_BODY:return self.response(413,"body_too_large")
        if n==0:return self.response(400,"empty_body")
        if self.one("Content-Type")!="application/json":return self.response(415,"unsupported_content_type")
        source,key_id,event_id,timestamp,sig=(self.one(name) for name in ("X-Source","X-Key-Id","X-Event-Id","X-Timestamp","X-Signature"))
        if source not in SOURCES or not isinstance(key_id,str) or not ID.fullmatch(key_id) or not isinstance(event_id,str) or not ID.fullmatch(event_id):
            return self.response(401,"authentication_rejected")
        if not isinstance(timestamp,str) or not re.fullmatch(r"[1-9][0-9]{9}",timestamp) or not isinstance(sig,str) or not SIG.fullmatch(sig):
            return self.response(401,"authentication_rejected")
        key=self.server.keys.get((source,key_id))
        now=int(self.server.clock())
        if key is None or abs(now-int(timestamp))>WINDOW:return self.response(401,"authentication_rejected")
        try:raw=self.rfile.read(n)
        except (TimeoutError,socket.timeout):return self.response(408,"request_timeout")
        if len(raw)!=n:return self.response(400,"incomplete_body")
        if not hmac.compare_digest(signature(key,source,key_id,event_id,timestamp,raw),sig):
            return self.response(401,"authentication_rejected")
        # Check freshness again after body read; never parse payload before authenticating bytes.
        now=int(self.server.clock())
        if abs(now-int(timestamp))>WINDOW:return self.response(401,"authentication_rejected")
        if not valid_payload(raw,source,event_id):return self.response(422,"invalid_payload")
        return self.receive(source,event_id,hashlib.sha256(raw).hexdigest(),now)
    def receive(self,source,event_id,digest,now):
        try:outcome=self.server.store.claim(source,event_id,digest,now)
        except sqlite3.Error:return self.response(503,"receipt_store_unavailable")
        if outcome in ("duplicate","conflict"):return self.response(409,"event_already_received")
        if outcome=="capacity":return self.response(503,"receipt_store_capacity")
        if outcome!="accepted":return self.response(503,"receipt_store_unavailable")
        return self.response(202,"fixture_received")
