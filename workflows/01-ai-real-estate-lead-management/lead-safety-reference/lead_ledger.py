"""Synthetic-only lead intake, CRM reconciliation and measurement reference."""
from contextlib import contextmanager
from hashlib import sha256
import json
import re
import sqlite3

ID=re.compile(r"^fixture-[a-z0-9-]{1,60}$")
EMAIL=re.compile(r"^[a-z0-9][a-z0-9._+-]{0,63}@example\.invalid$")
FIELDS={"fixtureOnly","event","email","contact_key","intent","area","timeline","permission","source"}
class Held(ValueError): pass

def hash_json(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def normalize(x):
    if not isinstance(x,dict) or set(x)!=FIELDS or x["fixtureOnly"] is not True:
        raise Held("synthetic input required")
    if not all(isinstance(x[k],str) and ID.fullmatch(x[k]) for k in ("event","contact_key")):
        raise Held("invalid fixture identity")
    if not isinstance(x["email"],str) or not EMAIL.fullmatch(x["email"].strip().lower()):
        raise Held("synthetic email required")
    if not isinstance(x["intent"],str) or x["intent"] not in ("purchase","investment","partnership","other","unknown"):
        raise Held("invalid intent")
    if not isinstance(x["timeline"],str) or x["timeline"] not in ("within_90_days","within_year","unknown"):
        raise Held("invalid timeline")
    if not isinstance(x["area"],str) or not (ID.fullmatch(x["area"]) or x["area"]=="unknown"):
        raise Held("invalid area")
    if type(x["permission"]) is not bool or not isinstance(x["source"],str) or x["source"] not in ("organic_search","referral","social","direct","unknown"):
        raise Held("invalid permission or attribution")
    return {**x,"email":x["email"].strip().lower()}

class Ledger:
    def __init__(self,path):
        self.path=str(path)
        with self.db() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS leads (
                id TEXT PRIMARY KEY,email TEXT UNIQUE,contact_key TEXT UNIQUE,source TEXT,
                revision INTEGER,digest TEXT,eligible INTEGER,qualified INTEGER,crm_state TEXT,crm_id TEXT UNIQUE,
                won INTEGER,sale_ref TEXT UNIQUE)""")
            c.execute("CREATE TABLE IF NOT EXISTS events (event TEXT PRIMARY KEY, digest TEXT, lead_id TEXT)")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            with c:
                c.execute("BEGIN IMMEDIATE")
                yield c
        finally: c.close()
    def intake(self,raw):
        x=normalize(raw); event_hash=hash_json(x)
        eligible=int(x["permission"] and x["intent"] in ("purchase","investment","partnership") and x["area"]!="unknown" and x["timeline"]!="unknown")
        with self.db() as c:
            old=c.execute("SELECT digest,lead_id FROM events WHERE event=?",(x["event"],)).fetchone()
            if old:
                if old[0]!=event_hash: raise Held("conflicting event replay")
                return {"id":old[1],"replay":True}
            matches=c.execute("SELECT id,email,contact_key,revision,crm_state,won FROM leads WHERE email=? OR contact_key=?",(x["email"],x["contact_key"])).fetchall()
            if len(matches)>1 or (matches and (matches[0][1]!=x["email"] or matches[0][2]!=x["contact_key"])):
                raise Held("identity conflict; manual review")
            # Avoid changing a record during an uncertain CRM write or after a confirmed won observation.
            if matches and (matches[0][4] in ("in_flight","uncertain") or matches[0][5]):
                raise Held("pending CRM reconciliation or closed record")
            data={k:v for k,v in x.items() if k not in ("event","source")}
            d=hash_json(data)
            if matches:
                lead=matches[0][0]
                existing=c.execute("SELECT digest FROM leads WHERE id=?",(lead,)).fetchone()[0]
                if existing!=d:
                    c.execute("""UPDATE leads SET revision=revision+1,digest=?,eligible=?,qualified=0,crm_state='pending'
                                 WHERE id=?""",(d,eligible,lead))
            else:
                lead="fixture-lead-"+sha256((x["email"]+"|"+x["contact_key"]).encode()).hexdigest()[:24]
                c.execute("INSERT INTO leads VALUES (?,?,?,?,1,?,?,0,'pending',NULL,0,NULL)",
                          (lead,x["email"],x["contact_key"],x["source"],d,eligible))
            c.execute("INSERT INTO events VALUES (?,?,?)",(x["event"],event_hash,lead))
        return {"id":lead,"replay":False}
    def snapshot(self,lead):
        with self.db() as c:
            r=c.execute("SELECT revision,digest,eligible,qualified,crm_state,crm_id,won,source FROM leads WHERE id=?",(lead,)).fetchone()
            if not r: raise Held("unknown lead")
            return dict(zip(("revision","digest","eligible","qualified","crm_state","crm_id","won","first_source"),r))
    def qualify(self,lead,revision,digest,approved):
        if approved is not True or type(revision) is not int: raise Held("explicit review required")
        with self.db() as c:
            n=c.execute("""UPDATE leads SET qualified=1 WHERE id=? AND revision=? AND digest=? AND eligible=1 AND won=0""",
                        (lead,revision,digest)).rowcount
            if n!=1: raise Held("qualification not confirmed")
    def claim_sync(self,lead,revision,digest):
        if type(revision) is not int: raise Held("invalid revision")
        with self.db() as c:
            n=c.execute("UPDATE leads SET crm_state='in_flight' WHERE id=? AND revision=? AND digest=? AND crm_state='pending'",
                        (lead,revision,digest)).rowcount
            if n!=1: raise Held("CRM claim unavailable")
    def mark_uncertain(self,lead):
        with self.db() as c:
            if c.execute("UPDATE leads SET crm_state='uncertain' WHERE id=? AND crm_state='in_flight'",(lead,)).rowcount!=1:
                raise Held("no in-flight CRM claim")
    def confirm_sync(self,lead,observation):
        if (not isinstance(observation,dict) or observation.get("fixtureOnly") is not True or observation.get("independentReadback") is not True
            or observation.get("lead_id")!=lead or not isinstance(observation.get("crm_id"),str) or not ID.fullmatch(observation["crm_id"])
            or type(observation.get("revision")) is not int):
            raise Held("CRM readback not verified")
        with self.db() as c:
            try:
                n=c.execute("""UPDATE leads SET crm_state='confirmed',crm_id=? WHERE id=? AND revision=? AND digest=?
                    AND crm_state IN ('in_flight','uncertain') AND (crm_id IS NULL OR crm_id=?)""",
                    (observation["crm_id"],lead,observation["revision"],observation.get("digest"),observation["crm_id"])).rowcount
            except sqlite3.IntegrityError:
                raise Held("CRM record already linked") from None
            if n!=1: raise Held("CRM readback mismatch")
    def record_won(self,lead,observation):
        if (not isinstance(observation,dict) or observation.get("fixtureOnly") is not True
            or observation.get("independentReadback") is not True or observation.get("stage")!="won"
            or observation.get("lead_id")!=lead or not isinstance(observation.get("sale_ref"),str) or not ID.fullmatch(observation["sale_ref"])
            or type(observation.get("revision")) is not int):
            raise Held("won observation unverified")
        with self.db() as c:
            try:
                n=c.execute("""UPDATE leads SET won=1,sale_ref=? WHERE id=? AND qualified=1 AND crm_state='confirmed'
                    AND crm_id=? AND revision=? AND digest=? AND won=0""",
                    (observation["sale_ref"],lead,observation.get("crm_id"),observation["revision"],observation.get("digest"))).rowcount
            except sqlite3.IntegrityError:
                raise Held("duplicate sale reference") from None
            if n!=1: raise Held("unqualified, unconfirmed or repeated conversion")
    def report(self):
        with self.db() as c:
            counts=c.execute("SELECT count(*),coalesce(sum(qualified),0),coalesce(sum(CASE WHEN crm_state='confirmed' THEN 1 ELSE 0 END),0),coalesce(sum(won),0) FROM leads").fetchone()
            sources={s:n for s,n in c.execute("SELECT source,count(*) FROM leads GROUP BY source ORDER BY source")}
        return {"fixtureOnly":True,"unique_fixture_leads":counts[0],"qualified_fixture_leads":counts[1],
                "confirmed_fixture_crm":counts[2],"fixture_won":counts[3],"first_source_counts":sources,
                "production_conversions":0,"analytics_events_sent":0}

