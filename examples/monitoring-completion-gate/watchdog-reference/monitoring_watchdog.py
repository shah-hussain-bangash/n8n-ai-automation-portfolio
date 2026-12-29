"""Independent synthetic monitoring watchdog + transactional incident ledger.

No network requests, real websites, schedules or notification delivery.
"""
from contextlib import contextmanager
import hashlib
import json
import re
import sqlite3

SITE = re.compile(r"^fixture-site-[a-z0-9-]{1,32}$")
PERIOD = 3600
GRACE = 300
FAILURES = RECOVERIES = 2

class Held(ValueError):
    pass

def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

class Monitor:
    def __init__(self, path, sites):
        if not isinstance(sites, list) or not 1 <= len(sites) <= 100 or not all(isinstance(s,str) and SITE.fullmatch(s) for s in sites) or len(set(sites)) != len(sites):
            raise Held("invalid synthetic inventory")
        self.path = str(path)
        self.sites = sorted(sites)
        with self.db() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), inventory TEXT, last_slot INTEGER, gap INTEGER)")
            conn.execute("CREATE TABLE IF NOT EXISTS sites (id TEXT PRIMARY KEY, state TEXT, failures INTEGER, recoveries INTEGER)")
            conn.execute("CREATE TABLE IF NOT EXISTS cycles (slot INTEGER PRIMARY KEY, fingerprint TEXT, status TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS events (slot INTEGER, type TEXT, site TEXT, PRIMARY KEY(slot,type,site))")
            conn.execute("INSERT OR IGNORE INTO meta VALUES (1,?,0,0)", (json.dumps(self.sites),))
            if conn.execute("SELECT inventory FROM meta").fetchone()[0] != json.dumps(self.sites):
                raise Held("inventory changed; independent reconciliation required")
            for site in self.sites:
                conn.execute("INSERT OR IGNORE INTO sites VALUES (?, 'unknown', 0, 0)", (site,))

    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.path, timeout=10)
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                yield conn
        finally:
            conn.close()

    def classify(self, slot, batch):
        if batch is None:
            return "missing_run", {}
        if not isinstance(batch,dict) or batch.get("fixtureOnly") is not True or type(batch.get("slot")) is not int or batch.get("slot") != slot:
            return "invalid_batch", {}
        if batch.get("terminalExecuted") is not True:
            return "terminal_not_verified", {}
        if type(batch.get("completedAt")) is not int or not slot*PERIOD <= batch["completedAt"] <= slot*PERIOD+GRACE:
            return "late_or_invalid_completion", {}
        results = batch.get("results")
        if not isinstance(results,list) or len(results) != len(self.sites):
            return "coverage_incomplete", {}
        observations = {}
        for r in results:
            if not isinstance(r,dict) or not isinstance(r.get("site"),str) or r["site"] not in self.sites or r["site"] in observations:
                return "coverage_incomplete", {}
            # Transport errors and HTTP 4xx are not conclusive outage evidence.
            status = r.get("httpStatus")
            if type(status) is not int or r.get("transportOk") is not True:
                return "observation_uncertain", {}
            if 200 <= status <= 299 and r.get("contentVerified") is True:
                observations[r["site"]] = "healthy"
            elif 500 <= status <= 599:
                observations[r["site"]] = "failed"
            else:
                return "observation_uncertain", {}
        return "complete", observations

    def evaluate(self, slot, now, batch):
        # Independent caller closes each expected slot after its grace deadline.
        if type(slot) is not int or slot < 1 or type(now) is not int or now < slot*PERIOD+GRACE:
            raise Held("slot not due")
        if batch is not None and (not isinstance(batch,dict) or batch.get("fixtureOnly") is not True):
            raise Held("synthetic inputs only")
        fp = digest(batch)
        with self.db() as conn:
            old = conn.execute("SELECT fingerprint,status FROM cycles WHERE slot=?", (slot,)).fetchone()
            if old:
                if old[0] != fp:
                    raise Held("conflicting replay; review required")
                return {"status":old[1],"replay":True}
            last,gap = conn.execute("SELECT last_slot,gap FROM meta").fetchone()
            if slot != last+1:
                raise Held("missing preceding cycle; evaluate it explicitly")
            status, obs = self.classify(slot,batch)
            def event(kind,site="monitor"):
                conn.execute("INSERT INTO events VALUES (?,?,?)",(slot,kind,site))
            if status != "complete":
                if not gap:
                    event("monitor_gap_opened")
                gap = 1
                # Do not infer site recovery or outage from incomplete observations.
                conn.execute("UPDATE sites SET failures=0,recoveries=0")
            else:
                if gap:
                    event("monitor_gap_resolved")
                gap = 0
                for site,value in obs.items():
                    state,fails,recovers=conn.execute("SELECT state,failures,recoveries FROM sites WHERE id=?",(site,)).fetchone()
                    if value=="failed":
                        fails=min(FAILURES,fails+1)
                        recovers=0
                        if state!="incident" and fails>=FAILURES:
                            state="incident"
                            event("incident_opened",site)
                    else:
                        fails=0
                        recovers=min(RECOVERIES,recovers+1)
                        if state=="incident" and recovers>=RECOVERIES:
                            state="healthy"
                            event("incident_recovered",site)
                        elif state=="unknown" and recovers>=RECOVERIES:
                            state="healthy"
                    conn.execute("UPDATE sites SET state=?,failures=?,recoveries=? WHERE id=?",(state,fails,recovers,site))
            conn.execute("INSERT INTO cycles VALUES (?,?,?)",(slot,fp,status))
            conn.execute("UPDATE meta SET last_slot=?,gap=?",(slot,gap))
            return {"status":status,"replay":False}

    def snapshot(self):
        with self.db() as conn:
            return {"sites":{r[0]:{"state":r[1],"failures":r[2],"recoveries":r[3]} for r in conn.execute("SELECT * FROM sites ORDER BY id")},
                    "events":[{"slot":r[0],"type":r[1],"site":r[2]} for r in conn.execute("SELECT * FROM events ORDER BY slot,type,site")],
                    "gap":bool(conn.execute("SELECT gap FROM meta").fetchone()[0])}

