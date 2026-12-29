"""Disposable SQLite replay rehearsal; no PostgreSQL or network connection."""
import copy
import json
import sqlite3
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
bundle = json.loads(subprocess.check_output(["node", str(BASE / "test-fixtures.mjs"), "--bundle"], text=True))
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE runs (site TEXT, run TEXT, score REAL, advisory TEXT, PRIMARY KEY(site,run));
CREATE TABLE issues (site TEXT, run TEXT, issue TEXT, severity TEXT, PRIMARY KEY(site,run,issue));
CREATE TABLE advice (site TEXT, run TEXT, issue TEXT, suggestion TEXT, PRIMARY KEY(site,run,issue));
""")

def persist(payload, fault=None):
    r = payload["run"]
    groups = {
      "runs": ("INSERT INTO runs VALUES (?,?,?,?) ON CONFLICT(site,run) DO UPDATE SET score=excluded.score, advisory=excluded.advisory", [(r["siteId"],r["runId"],r["score"],r["advisoryStatus"])]),
      "issues": ("INSERT INTO issues VALUES (?,?,?,?) ON CONFLICT(site,run,issue) DO UPDATE SET severity=excluded.severity", [(x["siteId"],x["runId"],x["id"],x["severity"]) for x in payload["issues"]]),
      "advice": ("INSERT INTO advice VALUES (?,?,?,?) ON CONFLICT(site,run,issue) DO UPDATE SET suggestion=excluded.suggestion", [(x["siteId"],x["runId"],x["findingId"],x["suggestion"]) for x in payload["advice"]]),
    }
    statuses = {}
    for name, (sql, rows) in groups.items():
        if (name != "runs" and statuses.get("runs") != "committed") or (name == "advice" and statuses.get("issues") != "committed"):
            statuses[name] = "blocked_dependency"
            continue
        try:
            with db:
                db.executemany(sql, rows)
                if fault == name:
                    raise sqlite3.OperationalError("synthetic transaction failure")
            statuses[name] = "committed"
        except sqlite3.Error:
            statuses[name] = "failed"
    return {"status":"complete" if all(v == "committed" for v in statuses.values()) else "partial", "tables":statuses}

results = []
def check(name, fn):
    try:
        fn()
        results.append({"name":name,"status":"passed"})
    except Exception as exc:
        results.append({"name":name,"status":"failed","error":str(exc)})

def counts():
    return tuple(db.execute("SELECT COUNT(*) FROM " + name).fetchone()[0] for name in ("runs","issues","advice"))

def first():
    assert persist(bundle)["status"] == "complete"
    assert counts() == (1,1,1)
def replay():
    assert persist(bundle)["status"] == "complete"
    assert counts() == (1,1,1)
def update():
    b=copy.deepcopy(bundle)
    b["run"]["score"]=90
    b["issues"][0]["severity"]="P1"
    assert persist(b)["status"]=="complete"
    assert counts()==(1,1,1)
    assert db.execute("SELECT score FROM runs").fetchone()[0]==90
    assert db.execute("SELECT severity FROM issues").fetchone()[0]=="P1"
def partial():
    b=copy.deepcopy(bundle)
    b["run"]["runId"]="fixture-run-002"
    for x in b["issues"]+b["advice"]: x["runId"]="fixture-run-002"
    outcome=persist(b,fault="issues")
    assert outcome["status"]=="partial"
    assert outcome["tables"]=={"runs":"committed","issues":"failed","advice":"blocked_dependency"}
    assert counts()==(2,1,1)
    assert persist(b)["status"]=="complete"
    assert counts()==(2,2,2)
def quoted_text():
    b=copy.deepcopy(bundle)
    b["advice"][0]["suggestion"]="Review title's wording; keep prior notes."
    persist(b)
    assert db.execute("SELECT suggestion FROM advice WHERE run=?", ("fixture-run-001",)).fetchone()[0]==b["advice"][0]["suggestion"]

for name, fn in [("initial three-table persistence",first),("idempotent replay",replay),("existing keys updated",update),("partial-write rollback and retry",partial),("parameterized quoted text",quoted_text)]:
    check(name,fn)
print(json.dumps({"scope":"Disposable in-memory SQLite using synthetic bundle emitted by Code-node fixture; not PostgreSQL or native n8n", "passed":sum(x["status"]=="passed" for x in results),"failed":sum(x["status"]=="failed" for x in results),"results":results},indent=2))
db.close()
if any(x["status"]=="failed" for x in results): raise SystemExit(1)
