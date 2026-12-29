"""Synthetic watchdog tests, all temporary SQLite databases; no HTTP or alerting."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from monitoring_watchdog import Monitor, Held, PERIOD, GRACE

A,B="fixture-site-a","fixture-site-b"
def row(site,status=200,content=True,transport=True):
    return {"site":site,"httpStatus":status,"contentVerified":content,"transportOk":transport}
def batch(slot,rows=None,**changes):
    return {"fixtureOnly":True,"slot":slot,"terminalExecuted":True,"completedAt":slot*PERIOD+10,
            "results":rows if rows is not None else [row(A),row(B)],**changes}
def due(slot):
    return slot*PERIOD+GRACE
def put(m,slot,rows=None,**changes):
    return m.evaluate(slot,due(slot),batch(slot,rows,**changes))
def down(m,slot):
    return put(m,slot,[row(A,503),row(B)])
def state(m,site=A):
    return m.snapshot()["sites"][site]["state"]
def events(m):
    return [(x["slot"],x["type"],x["site"]) for x in m.snapshot()["events"]]
def held(fn):
    try: fn()
    except Held: return
    raise AssertionError("Expected hold")
def incident(m):
    down(m,1); down(m,2)
    assert state(m)=="incident"

def initial_healthy(m):
    put(m,1); assert state(m)=="unknown"
    put(m,2); assert state(m)==state(m,B)=="healthy" and not events(m)
def one_failure(m):
    down(m,1)
    assert state(m)=="unknown" and not events(m)
def two_failures(m):
    incident(m)
    assert events(m)==[(2,"incident_opened",A)] and state(m,B)=="healthy"
def repeated_failure(m):
    incident(m); down(m,3); down(m,4)
    assert events(m)==[(2,"incident_opened",A)]
def recovery_two_checks(m):
    incident(m); put(m,3)
    assert state(m)=="incident"
    put(m,4)
    assert state(m)=="healthy" and events(m)==[(2,"incident_opened",A),(4,"incident_recovered",A)]
def flapping_recovery(m):
    incident(m); put(m,3); down(m,4); put(m,5)
    assert state(m)=="incident"
    put(m,6)
    assert events(m)==[(2,"incident_opened",A),(6,"incident_recovered",A)]
def trigger_only(m):
    out=put(m,1,terminalExecuted=False)
    assert out["status"]=="terminal_not_verified" and events(m)==[(1,"monitor_gap_opened","monitor")]
    assert state(m)=="unknown"
def missing_schedule(m):
    assert m.evaluate(1,due(1),None)["status"]=="missing_run"
    assert m.snapshot()["gap"] is True
def repeated_gaps(m):
    for slot in (1,2,3): m.evaluate(slot,due(slot),None)
    assert events(m)==[(1,"monitor_gap_opened","monitor")]
def gap_recovered_not_site(m):
    incident(m); m.evaluate(3,due(3),None); put(m,4)
    assert state(m)=="incident" and not m.snapshot()["gap"]
    assert events(m)==[(2,"incident_opened",A),(3,"monitor_gap_opened","monitor"),(4,"monitor_gap_resolved","monitor")]
    put(m,5); assert state(m)=="healthy"
def incomplete_coverage(m):
    assert put(m,1,[row(A)])["status"]=="coverage_incomplete"
    assert state(m)=="unknown"
def duplicate_results(m):
    assert put(m,1,[row(A),row(A)])["status"]=="coverage_incomplete"
def unexpected_site(m):
    assert put(m,1,[row(A),row("fixture-site-other")])["status"]=="coverage_incomplete"
def transport_not_outage(m):
    assert put(m,1,[row(A,503,transport=False),row(B)])["status"]=="observation_uncertain"
    assert state(m)=="unknown"
def forbidden_not_outage(m):
    assert put(m,1,[row(A,403),row(B)])["status"]=="observation_uncertain"
    assert state(m)=="unknown"
def content_not_verified(m):
    assert put(m,1,[row(A,200,content=False),row(B)])["status"]=="observation_uncertain"
def gap_breaks_failure_streak(m):
    down(m,1); m.evaluate(2,due(2),None); down(m,3)
    assert state(m)=="unknown"
    down(m,4); assert state(m)=="incident"
def gap_breaks_recovery_streak(m):
    incident(m); put(m,3); m.evaluate(4,due(4),None); put(m,5)
    assert state(m)=="incident"
    put(m,6); assert state(m)=="healthy"
def late_completion(m):
    assert put(m,1,completedAt=due(1)+1)["status"]=="late_or_invalid_completion"
def before_deadline(m):
    held(lambda:m.evaluate(1,due(1)-1,batch(1)))
    assert not events(m)
def out_of_order(m):
    held(lambda:put(m,2)); assert not events(m)
def replay_idempotent(m):
    down(m,1); down(m,2)
    assert down(m,2)=={"status":"complete","replay":True}
    assert events(m)==[(2,"incident_opened",A)]
def conflicting_replay(m):
    down(m,1); held(lambda:put(m,1)); assert not events(m)
def restart_persistence(m):
    incident(m); reopened=Monitor(m.path,[A,B]); put(reopened,3)
    assert state(reopened)=="incident"
    put(reopened,4); assert state(reopened)=="healthy"
def inventory_change(m):
    held(lambda:Monitor(m.path,[A]))
def no_nonfixture(m):
    held(lambda:put(m,1,fixtureOnly=False))
    assert not events(m)
def concurrent_same_cycle(m):
    barrier=Barrier(2)
    def run():
        other=Monitor(m.path,[A,B])
        barrier.wait(timeout=5)
        return other.evaluate(1,due(1),None)["replay"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1,f2=pool.submit(run),pool.submit(run)
        assert sorted([f1.result(timeout=15),f2.result(timeout=15)])==[False,True]
    assert events(m)==[(1,"monitor_gap_opened","monitor")]

def main():
    cases=[initial_healthy,one_failure,two_failures,repeated_failure,recovery_two_checks,flapping_recovery,
           trigger_only,missing_schedule,repeated_gaps,gap_recovered_not_site,incomplete_coverage,duplicate_results,
           unexpected_site,transport_not_outage,forbidden_not_outage,content_not_verified,gap_breaks_failure_streak,
           gap_breaks_recovery_streak,late_completion,before_deadline,out_of_order,replay_idempotent,conflicting_replay,
           restart_persistence,inventory_change,no_nonfixture,concurrent_same_cycle]
    report=[]
    for case in cases:
        with TemporaryDirectory(prefix="watchdog-fixture-") as folder:
            case(Monitor(Path(folder)/"fixture.sqlite",[A,B]))
        report.append({"case":case.__name__,"status":"passed"})
    print(json.dumps({"scope":"Synthetic independent slot watchdog and local incident/event ledger",
                      "case_count":len(report),"cases":report,
                      "implementation_sha256":hashlib.sha256(Path(__file__).with_name("monitoring_watchdog.py").read_bytes()).hexdigest(),
                      "period_seconds":PERIOD,"grace_seconds":GRACE,"failure_threshold":2,"recovery_threshold":2,
                      "external_requests":0,"alerts_delivered":0,"production_changes":False},indent=2))
if __name__=="__main__":
    main()

