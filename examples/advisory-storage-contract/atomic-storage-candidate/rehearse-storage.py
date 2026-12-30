"""Actual disposable SQLite verification of the synthetic storage plan. No DB configuration."""
import copy
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TABLES=("websites","seo_runs","seo_issues","keyword_opportunities","pagespeed_results","analytics_snapshots")
SCHEMA="""
CREATE TABLE websites(site_id TEXT PRIMARY KEY, site_url TEXT NOT NULL);
CREATE TABLE seo_runs(site_id TEXT NOT NULL REFERENCES websites(site_id), run_id TEXT NOT NULL,
 score REAL CHECK(score BETWEEN 0 AND 100), digest TEXT NOT NULL, PRIMARY KEY(site_id,run_id));
CREATE TABLE seo_issues(site_id TEXT NOT NULL, run_id TEXT NOT NULL, issue_key TEXT NOT NULL,
 url TEXT NOT NULL, category TEXT NOT NULL, severity TEXT NOT NULL, PRIMARY KEY(site_id,run_id,issue_key),
 FOREIGN KEY(site_id,run_id) REFERENCES seo_runs(site_id,run_id));
CREATE TABLE keyword_opportunities(site_id TEXT NOT NULL, run_id TEXT NOT NULL, query TEXT NOT NULL,
 page TEXT NOT NULL, clicks INTEGER CHECK(clicks>=0), impressions INTEGER CHECK(impressions>=0),
 CHECK(clicks<=impressions), PRIMARY KEY(site_id,run_id,query,page),
 FOREIGN KEY(site_id,run_id) REFERENCES seo_runs(site_id,run_id));
CREATE TABLE pagespeed_results(site_id TEXT NOT NULL, run_id TEXT NOT NULL, url TEXT NOT NULL,
 strategy TEXT NOT NULL CHECK(strategy IN ('mobile','desktop')), score REAL CHECK(score BETWEEN 0 AND 100),
 PRIMARY KEY(site_id,run_id,url,strategy), FOREIGN KEY(site_id,run_id) REFERENCES seo_runs(site_id,run_id));
CREATE TABLE analytics_snapshots(site_id TEXT NOT NULL, run_id TEXT NOT NULL, clicks INTEGER CHECK(clicks>=0),
 impressions INTEGER CHECK(impressions>=0), sessions INTEGER CHECK(sessions>=0), CHECK(clicks<=impressions),
 PRIMARY KEY(site_id,run_id), FOREIGN KEY(site_id,run_id) REFERENCES seo_runs(site_id,run_id));
"""
def db():
    c=sqlite3.connect(":memory:",isolation_level=None)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(SCHEMA)
    return c
def node(flag, payload=None):
    r=subprocess.run(["node",str(ROOT/"test-fixtures.mjs"),flag],input="" if payload is None else json.dumps(payload),
        text=True,capture_output=True,check=True,timeout=10)
    return json.loads(r.stdout)
def desired(b):
    site,run=b["siteId"],b["runId"]
    key=(site,run)
    digest=hashlib.sha256(json.dumps(b,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    a=b["analytics"]
    return {
        "websites":[(site,b["siteUrl"])],
        "seo_runs":[(*key,b["overallScore"],digest)],
        "seo_issues":[(*key,r["issueKey"],r["url"],r["category"],r["severity"]) for r in b["issues"]],
        "keyword_opportunities":[(*key,r["query"],r["page"],r["clicks"],r["impressions"]) for r in b["keywords"]],
        "pagespeed_results":[(*key,r["url"],r["strategy"],r["score"]) for r in b["performance"]],
        "analytics_snapshots":[(*key,a["clicks"],a["impressions"],a["sessions"])]}
def snapshot(c):
    return {t:sorted(c.execute(f"SELECT * FROM {t}").fetchall(),key=repr) for t in TABLES}
def scoped(c,b):
    return {t:sorted(c.execute(f"SELECT * FROM {t} WHERE site_id=?"+("" if t=="websites" else " AND run_id=?"),
        (b["siteId"],) if t=="websites" else (b["siteId"],b["runId"])).fetchall(),key=repr) for t in TABLES}
def reconcile(c,b,expected):
    actual=scoped(c,b)
    outcomes={t:{"expected":len(expected[t]),"observed":len(actual[t]),
        "matches":actual[t]==sorted(expected[t],key=repr)} for t in TABLES}
    return outcomes,all(v["matches"] for v in outcomes.values())
def apply(c,payload,fail_after=None,lost_ack=False):
    # Never accept a caller-supplied plan: execute the exact local synthetic validator.
    plan=node("--plan",payload)
    if plan["status"]!="validated_plan":
        return {"status":"invalid_input","write_attempted":False,"outcomes":{}}
    b=plan["bundle"]; expected=desired(b)
    assert plan["plannedCounts"]=={t:len(expected[t]) for t in TABLES}
    before=snapshot(c)
    c.execute("BEGIN IMMEDIATE")
    try:
        older=c.execute("SELECT digest FROM seo_runs WHERE site_id=? AND run_id=?",(b["siteId"],b["runId"])).fetchone()
        if older:
            outcomes,matches=reconcile(c,b,expected)
            c.execute("ROLLBACK")
            return {"status":"replay_verified" if matches else "conflicting_replay","write_attempted":False,"outcomes":outcomes}
        for t in TABLES:
            if t=="websites":
                existing=c.execute("SELECT * FROM websites WHERE site_id=?",(b["siteId"],)).fetchone()
                if existing and existing!=expected[t][0]: raise ValueError("site identity conflict")
                if not existing: c.execute("INSERT INTO websites VALUES (?,?)",expected[t][0])
            elif expected[t]:
                placeholders=",".join("?" for _ in expected[t][0])
                c.executemany(f"INSERT INTO {t} VALUES ({placeholders})",expected[t])
            if t==fail_after: raise sqlite3.IntegrityError("synthetic injected failure")
        outcomes,matches=reconcile(c,b,expected)
        if not matches: raise ValueError("precommit mismatch")
        c.execute("COMMIT")
    except (sqlite3.Error,ValueError):
        if c.in_transaction:
            c.execute("ROLLBACK")
            return {"status":"rolled_back_verified" if snapshot(c)==before else "unknown",
                    "write_attempted":True,"outcomes":{}}
        return {"status":"unknown","write_attempted":True,"outcomes":{}}
    if lost_ack:
        # Simulated lost acknowledgement: never label successful until separate read verification.
        return {"status":"unknown","write_attempted":True,"outcomes":{}}
    outcomes,matches=reconcile(c,b,expected)
    return {"status":"committed_verified" if matches else "unknown","write_attempted":True,"outcomes":outcomes}

def main():
    seed=node("--seed"); cases=[]
    def passed(name,report=None):
        cases.append({"case":name,"status":"passed",**({"result":report} if report else {})})
    c=db();r=apply(c,seed);assert r["status"]=="committed_verified" and all(x["matches"] for x in r["outcomes"].values());passed("six_table_atomic_commit",r)
    before=snapshot(c);r=apply(c,seed);assert r["status"]=="replay_verified" and snapshot(c)==before;passed("identical_replay_no_write",r)
    x=copy.deepcopy(seed);x["issues"].reverse();r=apply(c,x);assert r["status"]=="replay_verified" and snapshot(c)==before;passed("reordered_replay")
    x=copy.deepcopy(seed);x["overallScore"]=0;r=apply(c,x);assert r["status"]=="conflicting_replay" and snapshot(c)==before;passed("same_key_changed_score_rejected",r)
    x=copy.deepcopy(seed);x["issues"].pop();r=apply(c,x);assert r["status"]=="conflicting_replay" and snapshot(c)==before;passed("same_key_changed_children_rejected")
    assert c.execute("SELECT sessions,clicks FROM analytics_snapshots").fetchone()==(None,0);passed("null_and_zero_distinct")
    assert c.execute("SELECT query FROM keyword_opportunities").fetchone()[0]==seed["keywords"][0]["query"];passed("quoted_comma_parameter_binding")
    x=copy.deepcopy(seed);x["runId"]="fixture-run-b";r=apply(c,x);assert r["status"]=="committed_verified";assert c.execute("SELECT count(*) FROM seo_issues").fetchone()[0]==4;passed("historical_issue_identity_scoped_by_run")
    x=copy.deepcopy(seed);x["siteId"]="fixture-site-b";r=apply(c,x);assert r["status"]=="committed_verified";assert c.execute("SELECT count(*) FROM seo_runs").fetchone()[0]==3;passed("same_run_id_different_site_isolated")
    x=copy.deepcopy(seed);x["runId"]="fixture-run-empty";x["issues"]=[];x["keywords"]=[];x["performance"]=[];r=apply(c,x);assert r["status"]=="committed_verified" and r["outcomes"]["seo_issues"]=={"expected":0,"observed":0,"matches":True};passed("legitimate_empty_children",r)
    before=snapshot(c);x=copy.deepcopy(seed);x["runId"]=" ";r=apply(c,x);assert r["status"]=="invalid_input" and not r["write_attempted"] and snapshot(c)==before;passed("invalid_plan_no_transaction")
    for t in TABLES:
        d=db();r=apply(d,seed,fail_after=t);assert r["status"]=="rolled_back_verified" and all(not rows for rows in snapshot(d).values());passed("rollback_after_"+t,r)
        r=apply(d,seed);assert r["status"]=="committed_verified";passed("retry_after_"+t)
    d=db();assert apply(d,seed)["status"]=="committed_verified";prior=snapshot(d)
    x=copy.deepcopy(seed);x["runId"]="fixture-run-later";r=apply(d,x,fail_after="analytics_snapshots")
    assert r["status"]=="rolled_back_verified" and snapshot(d)==prior;passed("rollback_preserves_existing_history")
    d.execute("UPDATE seo_issues SET severity='P4' WHERE issue_key='fixture-issue-a'")
    r=apply(d,seed);assert r["status"]=="conflicting_replay" and r["outcomes"]["seo_issues"]["observed"]==2 and not r["outcomes"]["seo_issues"]["matches"];passed("same_count_changed_row_not_false_success")
    d=db();r=apply(d,seed,lost_ack=True);assert r["status"]=="unknown";passed("lost_ack_not_success",r)
    r=apply(d,seed);assert r["status"]=="replay_verified";passed("lost_ack_reconciled_by_same_bundle",r)
    d.execute("DELETE FROM seo_issues");r=apply(d,seed);assert r["status"]=="conflicting_replay" and not r["outcomes"]["seo_issues"]["matches"];passed("missing_child_not_false_success",r)
    try: d.execute("INSERT INTO analytics_snapshots VALUES (?,?,?,?,?)",("fixture-absent","fixture-run",0,0,0))
    except sqlite3.IntegrityError: passed("foreign_key_rejects_orphan")
    else: raise AssertionError("orphan accepted")
    print(json.dumps({"scope":"actual in-memory SQLite; exact local Code-node plan validation", "sqlite_version":sqlite3.sqlite_version,
         "passed":len(cases),"failed":0,"cases":cases,"production_changes":False,"external_database_connections":0},indent=2))
if __name__=="__main__":main()
