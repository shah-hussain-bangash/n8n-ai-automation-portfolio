"""Private fixture adapter. Only receipt metadata is forwarded, no automatic retry."""
import http.client
import json
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime-webhook-ingress"))
from gateway import FixtureHandler,FixtureServer

class DeliveryStore:
    def __init__(self,path):
        self.path=Path(path)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS receipt(source TEXT NOT NULL,event_id TEXT NOT NULL,digest TEXT NOT NULL,received_at INTEGER NOT NULL,state TEXT NOT NULL CHECK(state IN ('pending','acknowledged','review_required')),attempts INTEGER NOT NULL CHECK(attempts=1),PRIMARY KEY(source,event_id))")
        self.path.chmod(0o600)
    def claim(self,source,event_id,digest,now):
        with sqlite3.connect(self.path,timeout=5) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM receipt WHERE source=? AND event_id=?",(source,event_id)).fetchone():return False
            if db.execute("SELECT count(*) FROM receipt").fetchone()[0]>=2048:raise sqlite3.OperationalError("capacity")
            db.execute("INSERT INTO receipt VALUES(?,?,?,?,'pending',1)",(source,event_id,digest,now))
            return True
    def finish(self,source,event_id,state):
        if state not in ("acknowledged","review_required"):raise ValueError("invalid state")
        with sqlite3.connect(self.path,timeout=5) as db:
            if db.execute("UPDATE receipt SET state=? WHERE source=? AND event_id=? AND state='pending'",(state,source,event_id)).rowcount!=1:raise sqlite3.OperationalError("state mismatch")
    def rows(self):
        with sqlite3.connect(self.path) as db:return db.execute("SELECT source,event_id,digest,state,attempts FROM receipt ORDER BY source,event_id").fetchall()

class NativeForwarder:
    def __init__(self,host,secret):self.host=host;self.secret=secret
    def request(self,payload,header=True,wrong=False):
        conn=http.client.HTTPConnection(self.host,5678,timeout=15)
        try:
            headers={"Content-Type":"application/json"}
            if header:headers["X-Fixture-Internal"]="invalid-fixture-secret" if wrong else self.secret
            conn.request("POST","/webhook/fixture-native-receipt",json.dumps(payload,separators=(",",":")).encode(),headers)
            r=conn.getresponse();raw=r.read(4097)
            if len(raw)>4096:raise ValueError("oversize response")
            try:body=json.loads(raw)
            except (ValueError,UnicodeError):body=None
            return r.status,body
        finally:conn.close()
    def __call__(self,payload):
        status,out=self.request(payload)
        expected={k:payload[k] for k in ("source","eventId","bodySha256")}
        return status==200 and isinstance(out,dict) and isinstance(out.get("result"),dict) and out["result"].get("status") in ("inserted","duplicate") and all(out["result"].get(k)==v for k,v in expected.items())

class ConnectedHandler(FixtureHandler):
    def receive(self,source,event_id,digest,now):
        try:claimed=self.server.store.claim(source,event_id,digest,now)
        except sqlite3.Error:return self.response(503,"receipt_store_unavailable")
        if not claimed:return self.response(409,"event_already_received")
        payload={"fixtureOnly":True,"source":source,"eventId":event_id,"bodySha256":digest}
        try:acked=self.server.forwarder(payload) is True
        except Exception:acked=False
        state="acknowledged" if acked else "review_required"
        try:self.server.store.finish(source,event_id,state)
        except sqlite3.Error:return self.response(503,"delivery_review_required")
        return self.response(202,"fixture_forwarded") if acked else self.response(503,"delivery_review_required")

class ConnectedServer(FixtureServer):
    def __init__(self,store,keys,forwarder,clock):
        super().__init__(store,keys,clock);self.forwarder=forwarder;self.RequestHandlerClass=ConnectedHandler
