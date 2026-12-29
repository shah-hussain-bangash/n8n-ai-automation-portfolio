"""Fixture-only local transfer and quota reference; no provider API or network calls."""
from contextlib import contextmanager
import hashlib
import json
import re
import sqlite3

IDENT = re.compile(r"^fixture-[a-z0-9-]{1,60}$")
HASH = re.compile(r"^[a-f0-9]{64}$")
MAX_BYTES = 1024 * 1024
MAX_RETRIES = 3
class Held(ValueError):
    pass

def sha(data):
    return hashlib.sha256(data).hexdigest()

class TransferLedger:
    def __init__(self, path, allowed):
        if not isinstance(allowed,list) or not allowed or not all(isinstance(x,str) and IDENT.fullmatch(x) for x in allowed) or len(set(allowed))!=len(allowed):
            raise Held("invalid fixture folder list")
        self.path=str(path)
        self.allowed=sorted(allowed)
        with self.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), folders TEXT, quota_until INTEGER)")
            c.execute("INSERT OR IGNORE INTO settings VALUES (1,?,0)",(json.dumps(self.allowed),))
            if c.execute("SELECT folders FROM settings").fetchone()[0]!=json.dumps(self.allowed):
                raise Held("folder mapping changed")
            c.execute("""CREATE TABLE IF NOT EXISTS jobs (
                event TEXT PRIMARY KEY, source TEXT, version TEXT, folder TEXT, digest TEXT, size INTEGER,
                status TEXT, failures INTEGER, retry_at INTEGER, data BLOB,
                UNIQUE(source,version,folder), UNIQUE(folder,digest))""")
            c.execute("CREATE TABLE IF NOT EXISTS destination (event TEXT PRIMARY KEY, folder TEXT, digest TEXT, data BLOB)")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            with c:
                c.execute("BEGIN IMMEDIATE")
                yield c
        finally:
            c.close()
    def register(self,m):
        if not isinstance(m,dict) or set(m)!={"fixtureOnly","event","source","version","folder","sha256","size"} or m["fixtureOnly"] is not True:
            raise Held("synthetic manifest required")
        if not all(isinstance(m[k],str) and IDENT.fullmatch(m[k]) for k in ("event","source","version","folder")) or m["folder"] not in self.allowed:
            raise Held("invalid or unauthorized fixture routing")
        if not isinstance(m["sha256"],str) or not HASH.fullmatch(m["sha256"]) or type(m["size"]) is not int or not 1<=m["size"]<=MAX_BYTES:
            raise Held("invalid fixture file manifest")
        fields=(m["source"],m["version"],m["folder"],m["sha256"],m["size"])
        with self.db() as c:
            row=c.execute("SELECT source,version,folder,digest,size FROM jobs WHERE event=?",(m["event"],)).fetchone()
            if row:
                if row!=fields: raise Held("conflicting event replay")
                return "replay"
            try:
                c.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,'ready',0,0,?)",(m["event"],*fields,b""))
            except sqlite3.IntegrityError:
                raise Held("duplicate source version or content in destination") from None
        return "registered"
    def _job(self,c,event):
        row=c.execute("SELECT status,failures,retry_at,data,size,digest,folder FROM jobs WHERE event=?",(event,)).fetchone()
        if row is None: raise Held("unknown transfer")
        return row
    def _available(self,c,row,now):
        if type(now) is not int or now<0: raise Held("invalid clock")
        if row[0] not in ("ready","staging","deferred"): raise Held("transfer held")
        if now<max(row[2],c.execute("SELECT quota_until FROM settings").fetchone()[0]):
            raise Held("quota defer active")
    def quota_rejected(self,event,now,retry_after=0):
        # Only an explicit, definitive pre-write rejection can enter a retryable state.
        if type(retry_after) is not int or not 0<=retry_after<=3600: raise Held("retry-after requires review")
        with self.db() as c:
            row=self._job(c,event)
            self._available(c,row,now)
            n=row[1]+1
            delay=max(30*2**(n-1),retry_after)
            until=now+delay
            c.execute("UPDATE settings SET quota_until=max(quota_until,?)",(until,))
            c.execute("UPDATE jobs SET status=?,failures=?,retry_at=? WHERE event=?",
                      ("held" if n>=MAX_RETRIES else "deferred",n,until,event))
            return {"retry_at":until,"held":n>=MAX_RETRIES}
    def append(self,event,offset,chunk,now):
        if type(offset) is not int or offset<0 or not isinstance(chunk,bytes) or not 1<=len(chunk)<=MAX_BYTES:
            raise Held("invalid chunk")
        with self.db() as c:
            row=self._job(c,event)
            self._available(c,row,now)
            data=row[3]
            if offset<len(data):
                if offset+len(chunk)<=len(data) and data[offset:offset+len(chunk)]==chunk: return "replay"
                raise Held("conflicting or overlapping chunk")
            if offset!=len(data) or len(data)+len(chunk)>row[4]: raise Held("invalid offset or length")
            c.execute("UPDATE jobs SET status='staging',data=? WHERE event=?",(data+chunk,event))
            return "staged"
    def mark_uncertain(self,event):
        with self.db() as c:
            row=self._job(c,event)
            if row[0] not in ("ready","staging","deferred"): raise Held("transfer not eligible")
            c.execute("UPDATE jobs SET status='uncertain' WHERE event=?",(event,))
    def reconcile_partial(self,event,observed_offset,observed_sha,independent):
        # Local fixture inspection only. No actual remote resume/session checks.
        with self.db() as c:
            row=self._job(c,event)
            if row[0]!="uncertain" or independent is not True or type(observed_offset) is not int or observed_offset!=len(row[3]) or observed_sha!=sha(row[3]):
                raise Held("partial readback mismatch")
            c.execute("UPDATE jobs SET status='staging' WHERE event=?",(event,))
    def commit(self,event,now):
        with self.db() as c:
            row=self._job(c,event)
            self._available(c,row,now)
            if len(row[3])!=row[4] or sha(row[3])!=row[5]:
                raise Held("size or SHA-256 mismatch")
            c.execute("INSERT INTO destination VALUES (?,?,?,?)",(event,row[6],row[5],row[3]))
            c.execute("UPDATE jobs SET status='committed' WHERE event=?",(event,))
    def verify(self,event):
        # Independently reread actual stored local bytes, not merely a receipt.
        with self.db() as c:
            row=self._job(c,event)
            dest=c.execute("SELECT folder,digest,data FROM destination WHERE event=?",(event,)).fetchone()
            if row[0] not in ("committed","verified"):
                raise Held("destination not eligible for verification")
            good=bool(dest and dest[0]==row[6] and dest[1]==row[5] and len(dest[2])==row[4] and sha(dest[2])==row[5])
            c.execute("UPDATE jobs SET status=? WHERE event=?",("verified" if good else "integrity_failed",event))
        if not good:
            raise Held("destination readback failed; manual reconciliation required")
        return {"bytes":len(dest[2]),"sha256":sha(dest[2])}
    def snapshot(self,event):
        with self.db() as c:
            row=self._job(c,event)
            return {"status":row[0],"failures":row[1],"offset":len(row[3]),"partial_sha256":sha(row[3]),"quota_until":c.execute("SELECT quota_until FROM settings").fetchone()[0]}

