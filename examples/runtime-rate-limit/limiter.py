"""Loopback-only admission reference. No external dispatch or production configuration."""
from contextlib import closing
from pathlib import Path
import sqlite3
import threading
import time
from gateway import FixtureServer, FixtureHandler, SOURCES

WINDOW=10
PER_SOURCE=3
GLOBAL=6

class RateStore:
    def __init__(self,path,clock=time.time):
        self.path=Path(path).resolve()
        self.clock=clock
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS policy(id INTEGER PRIMARY KEY CHECK(id=1), window INTEGER, per_source INTEGER, total INTEGER, last_seen INTEGER)")
            db.execute("INSERT OR IGNORE INTO policy VALUES(1,?,?,?,-1)",(WINDOW,PER_SOURCE,GLOBAL))
            db.execute("CREATE TABLE IF NOT EXISTS admission(source TEXT NOT NULL, admitted_at INTEGER NOT NULL)")
            if db.execute("SELECT window,per_source,total FROM policy WHERE id=1").fetchone()!=(WINDOW,PER_SOURCE,GLOBAL):
                raise ValueError("incompatible rate policy")
        self.path.chmod(0o600)
    def connect(self):
        return sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=0.25)
    def admit(self,source):
        if source not in SOURCES:raise ValueError("unknown scope")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now=int(self.clock())
            policy=db.execute("SELECT window,per_source,total,last_seen FROM policy WHERE id=1").fetchone()
            if policy is None or policy[:3]!=(WINDOW,PER_SOURCE,GLOBAL) or now<policy[3]:
                raise sqlite3.OperationalError("rate state unavailable")
            db.execute("UPDATE policy SET last_seen=? WHERE id=1",(now,))
            db.execute("DELETE FROM admission WHERE admitted_at<=?",(now-WINDOW,))
            rows=db.execute("SELECT source,admitted_at FROM admission ORDER BY admitted_at").fetchall()
            if len(rows)>GLOBAL or any(s not in SOURCES or t>now for s,t in rows):
                raise sqlite3.OperationalError("invalid rate state")
            own=[t for s,t in rows if s==source]
            if len(own)>PER_SOURCE:raise sqlite3.OperationalError("invalid scope state")
            wait=[]
            if len(own)>=PER_SOURCE:wait.append(own[0]+WINDOW-now)
            if len(rows)>=GLOBAL:wait.append(rows[0][1]+WINDOW-now)
            if wait:return max(wait)
            db.execute("INSERT INTO admission VALUES(?,?)",(source,now))
            return 0
    def rows(self):
        with closing(self.connect()) as db:
            return db.execute("SELECT source,admitted_at FROM admission ORDER BY admitted_at,source").fetchall()

class LimitedHandler(FixtureHandler):
    retry_after=None
    def end_headers(self):
        if self.retry_after is not None:self.send_header("Retry-After",str(self.retry_after))
        super().end_headers()
    def receive(self,source,event_id,digest,now):
        try:wait=self.server.rate.admit(source)
        except (sqlite3.Error,ValueError,OverflowError):
            return self.response(503,"rate_store_unavailable")
        if wait:
            self.retry_after=wait
            return self.response(429,"rate_limited")
        # Valid replays also consume admission budget; throttled requests never claim receipts.
        return super().receive(source,event_id,digest,now)

class LimitedServer(FixtureServer):
    request_queue_size=8
    def __init__(self,store,keys,rate,clock=time.time,slots=4):
        if type(slots) is not int or not 1<=slots<=16:raise ValueError("invalid slots")
        self.rate=rate
        self.slots=threading.BoundedSemaphore(slots)
        self.metrics_lock=threading.Lock()
        self.active=self.peak=self.overloaded=0
        super().__init__(store,keys,clock)
        self.RequestHandlerClass=LimitedHandler
    def metrics(self):
        with self.metrics_lock:return self.active,self.peak,self.overloaded
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            with self.metrics_lock:self.overloaded+=1
            # Best-effort response without reading or creating a new thread.
            body=b'{"status":"overloaded","dispatchEnabled":false,"productionValidated":false}'
            try:
                request.settimeout(0.1)
                request.sendall(b"HTTP/1.0 503 Service Unavailable\r\nContent-Type: application/json\r\nCache-Control: no-store\r\nConnection: close\r\nRetry-After: 1\r\nContent-Length: "+str(len(body)).encode()+b"\r\n\r\n"+body)
            except OSError:pass
            finally:self.shutdown_request(request)
            return
        with self.metrics_lock:
            self.active+=1
            self.peak=max(self.peak,self.active)
        try:super().process_request(request,client_address)
        except BaseException:
            self.release_slot()
            raise
    def release_slot(self):
        with self.metrics_lock:self.active-=1
        self.slots.release()
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.release_slot()
