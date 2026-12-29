"""Synthetic file routing, quota and recovery tests in disposable SQLite stores."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer_ledger import TransferLedger,Held,sha

A,B="fixture-folder-a","fixture-folder-b"
DATA=b"synthetic file contents\n\x00\xff"
EVENT="fixture-event-a"
BASE={"fixtureOnly":True,"event":EVENT,"source":"fixture-file-a","version":"fixture-version-a",
      "folder":A,"sha256":sha(DATA),"size":len(DATA)}
def held(fn):
    try: fn()
    except Held: return
    raise AssertionError("Expected hold")
def register(db): assert db.register(BASE)=="registered"
def stage(db): register(db); db.append(EVENT,0,DATA,0)
def commit(db): stage(db); db.commit(EVENT,0)
def valid_transfer(db):
    commit(db)
    assert db.snapshot(EVENT)["status"]=="committed"
    assert db.verify(EVENT)=={"bytes":len(DATA),"sha256":sha(DATA)}
    assert db.snapshot(EVENT)["status"]=="verified"
def duplicate_event(db):
    register(db); assert db.register(BASE)=="replay"
def conflicting_event(db):
    register(db); held(lambda:db.register({**BASE,"folder":B}))
def duplicate_source_version(db):
    register(db); held(lambda:db.register({**BASE,"event":"fixture-event-b","sha256":sha(b"different"),"size":9}))
def duplicate_content(db):
    register(db); held(lambda:db.register({**BASE,"event":"fixture-event-b","source":"fixture-file-b"}))
def separate_folder(db):
    register(db); assert db.register({**BASE,"event":"fixture-event-b","folder":B})=="registered"
def unauthorized_folder(db):
    held(lambda:db.register({**BASE,"folder":"fixture-folder-other"}))
def real_data_rejected(db):
    held(lambda:db.register({**BASE,"fixtureOnly":False}))
def invalid_hash(db):
    held(lambda:db.register({**BASE,"sha256":"bad"}))
def invalid_size(db):
    held(lambda:db.register({**BASE,"size":0})); held(lambda:db.register({**BASE,"size":2**20+1}))
def quota_shared(db):
    register(db)
    other={**BASE,"event":"fixture-event-b","folder":B}
    db.register(other)
    assert db.quota_rejected(EVENT,100,90)=={"retry_at":190,"held":False}
    held(lambda:db.append(other["event"],0,DATA,189))
    db.append(other["event"],0,DATA,190)
def quota_backoff(db):
    register(db)
    assert db.quota_rejected(EVENT,100)["retry_at"]==130
    held(lambda:db.append(EVENT,0,DATA,129))
    assert db.quota_rejected(EVENT,130)["retry_at"]==190
    assert db.quota_rejected(EVENT,190)=={"retry_at":310,"held":True}
    held(lambda:db.append(EVENT,0,DATA,999))
def invalid_retry_after(db):
    register(db); held(lambda:db.quota_rejected(EVENT,0,3601))
    assert db.snapshot(EVENT)["failures"]==0
def staged_replay(db):
    register(db); assert db.append(EVENT,0,DATA[:5],0)=="staged"
    assert db.append(EVENT,0,DATA[:5],0)=="replay"
    assert db.snapshot(EVENT)["offset"]==5
def conflicting_chunk(db):
    register(db); db.append(EVENT,0,DATA[:5],0)
    held(lambda:db.append(EVENT,0,b"wrong",0))
    held(lambda:db.append(EVENT,4,DATA[4:8],0))
    assert db.snapshot(EVENT)["offset"]==5
def missing_chunk(db):
    register(db); held(lambda:db.append(EVENT,1,DATA[1:],0))
    held(lambda:db.append(EVENT,0,DATA+b"x",0))
def interrupted_restart(db):
    register(db); db.append(EVENT,0,DATA[:5],0)
    reopened=TransferLedger(db.path,[A,B])
    assert reopened.snapshot(EVENT)["offset"]==5
    reopened.append(EVENT,5,DATA[5:],0)
    reopened.commit(EVENT,0); assert reopened.verify(EVENT)["sha256"]==sha(DATA)
def uncertain_reconcile(db):
    register(db); db.append(EVENT,0,DATA[:5],0); db.mark_uncertain(EVENT)
    held(lambda:db.append(EVENT,5,DATA[5:],0))
    held(lambda:db.reconcile_partial(EVENT,5,sha(DATA[:5]),False))
    held(lambda:db.reconcile_partial(EVENT,4,sha(DATA[:5]),True))
    held(lambda:db.reconcile_partial(EVENT,5,sha(b"wrong"),True))
    db.reconcile_partial(EVENT,5,sha(DATA[:5]),True)
    db.append(EVENT,5,DATA[5:],0); db.commit(EVENT,0); db.verify(EVENT)
def incomplete_commit(db):
    register(db); db.append(EVENT,0,DATA[:5],0)
    held(lambda:db.commit(EVENT,0))
    assert db.snapshot(EVENT)["status"]=="staging"
def corrupted_commit(db):
    register(db); db.append(EVENT,0,b"x"*len(DATA),0)
    held(lambda:db.commit(EVENT,0))
    assert db.snapshot(EVENT)["status"]=="staging"
def readback_corruption(db):
    commit(db)
    with db.db() as c: c.execute("UPDATE destination SET data=? WHERE event=?",(b"x"*len(DATA),EVENT))
    held(lambda:db.verify(EVENT))
    assert db.snapshot(EVENT)["status"]=="integrity_failed"
def verified_then_corrupted(db):
    valid_transfer(db)
    with db.db() as c: c.execute("UPDATE destination SET data=? WHERE event=?",(b"x"*len(DATA),EVENT))
    held(lambda:db.verify(EVENT))
    assert db.snapshot(EVENT)["status"]=="integrity_failed"
    held(lambda:db.commit(EVENT,0))
def readback_missing(db):
    commit(db)
    with db.db() as c: c.execute("DELETE FROM destination WHERE event=?",(EVENT,))
    held(lambda:db.verify(EVENT))
def uncommitted_not_verified(db):
    stage(db); held(lambda:db.verify(EVENT))
def final_replay_held(db):
    valid_transfer(db); held(lambda:db.commit(EVENT,0)); held(lambda:db.append(EVENT,0,DATA,0))
    assert db.verify(EVENT)["sha256"]==sha(DATA)
def quota_persists(db):
    register(db); db.quota_rejected(EVENT,0,60)
    reopened=TransferLedger(db.path,[A,B])
    held(lambda:reopened.append(EVENT,0,DATA,59))
    reopened.append(EVENT,0,DATA,60)
def changed_mapping(db):
    held(lambda:TransferLedger(db.path,[A]))
def concurrent_duplicate(db):
    barrier=Barrier(2)
    def run(n):
        other=TransferLedger(db.path,[A,B])
        barrier.wait(timeout=5)
        try: return other.register({**BASE,"event":f"fixture-event-{n}"})
        except Held: return "held"
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(run,"a"),pool.submit(run,"b")
        assert sorted([a.result(timeout=15),b.result(timeout=15)])==["held","registered"]
def concurrent_chunk(db):
    register(db); barrier=Barrier(2)
    def run():
        other=TransferLedger(db.path,[A,B]); barrier.wait(timeout=5)
        return other.append(EVENT,0,DATA,0)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(run),pool.submit(run)
        assert sorted([a.result(timeout=15),b.result(timeout=15)])==["replay","staged"]
    assert db.snapshot(EVENT)["offset"]==len(DATA)
def main():
    cases=[valid_transfer,duplicate_event,conflicting_event,duplicate_source_version,duplicate_content,separate_folder,
           unauthorized_folder,real_data_rejected,invalid_hash,invalid_size,quota_shared,quota_backoff,invalid_retry_after,
           staged_replay,conflicting_chunk,missing_chunk,interrupted_restart,uncertain_reconcile,incomplete_commit,
           corrupted_commit,readback_corruption,verified_then_corrupted,readback_missing,uncommitted_not_verified,final_replay_held,
           quota_persists,changed_mapping,concurrent_duplicate,concurrent_chunk]
    reports=[]
    for case in cases:
        with TemporaryDirectory(prefix="transfer-fixture-") as directory:
            case(TransferLedger(Path(directory)/"test.sqlite",[A,B]))
        reports.append({"case":case.__name__,"status":"passed"})
    print(json.dumps({"scope":"Local synthetic SQLite byte staging, quota decisions and destination readback",
                      "case_count":len(reports),"cases":reports,
                      "implementation_sha256":sha256(Path(__file__).with_name("transfer_ledger.py").read_bytes()).hexdigest(),
                      "sample_file_bytes":len(DATA),"sample_file_sha256":sha(DATA),"external_requests":0,
                      "drive_writes":0,"production_changes":False},indent=2))
if __name__=="__main__": main()

