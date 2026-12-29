"""Synthetic test suite. No Odoo, analytics or outreach connections."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from tempfile import TemporaryDirectory
from pathlib import Path
from hashlib import sha256
import json
from lead_ledger import Ledger,Held

BASE={"fixtureOnly":True,"event":"fixture-event-a","email":"fixture-a@example.invalid","contact_key":"fixture-contact-a",
      "intent":"purchase","area":"fixture-area-a","timeline":"within_90_days","permission":True,"source":"organic_search"}
def held(fn):
    try: fn()
    except Held: return
    raise AssertionError("Expected hold")
def intake(db,raw=BASE): return db.intake(raw)["id"]
def qualify(db,l):
    s=db.snapshot(l); db.qualify(l,s["revision"],s["digest"],True)
def claim(db,l):
    s=db.snapshot(l); db.claim_sync(l,s["revision"],s["digest"])
def obs(db,l,crm="fixture-crm-a"):
    s=db.snapshot(l)
    return {"fixtureOnly":True,"independentReadback":True,"lead_id":l,"crm_id":crm,"revision":s["revision"],"digest":s["digest"]}
def sync(db,l,crm="fixture-crm-a"):
    claim(db,l); db.confirm_sync(l,obs(db,l,crm))
def sale(db,l,crm="fixture-crm-a",ref="fixture-sale-a"):
    return {**obs(db,l,crm),"stage":"won","sale_ref":ref}
def full(db):
    l=intake(db); qualify(db,l); sync(db,l); db.record_won(l,sale(db,l)); return l
def new_lead(db,event="fixture-event-b"):
    return intake(db,{**BASE,"event":event,"email":"fixture-b@example.invalid","contact_key":"fixture-contact-b"})
def valid_lifecycle(db):
    full(db); r=db.report()
    assert [r[k] for k in ("unique_fixture_leads","qualified_fixture_leads","confirmed_fixture_crm","fixture_won")]==[1,1,1,1]
    assert r["production_conversions"]==r["analytics_events_sent"]==0
def invalid_email(db):
    held(lambda:intake(db,{**BASE,"email":""}))
    held(lambda:intake(db,{**BASE,"email":"not-valid"}))
def no_real_or_unmarked(db):
    held(lambda:intake(db,{**BASE,"fixtureOnly":False}))
    held(lambda:intake(db,{**BASE,"email":"notfixture@example.com"}))
def strict_permission(db):
    held(lambda:intake(db,{**BASE,"permission":"true"}))
def unqualified_without_permission(db):
    l=intake(db,{**BASE,"permission":False}); held(lambda:qualify(db,l))
    assert db.report()["qualified_fixture_leads"]==0
def missing_intent_area_timeline(db):
    for i,change in enumerate(({"intent":"unknown"},{"area":"unknown"},{"timeline":"unknown"})):
        l=intake(db,{**BASE,**change,"event":f"fixture-event-{i}","email":f"fixture-{i}@example.invalid","contact_key":f"fixture-contact-{i}"})
        held(lambda:qualify(db,l))
    assert db.report()["qualified_fixture_leads"]==0
def review_required(db):
    l=intake(db); s=db.snapshot(l)
    held(lambda:db.qualify(l,s["revision"],s["digest"],"true"))
    assert db.report()["qualified_fixture_leads"]==0
def exact_event_replay(db):
    l=intake(db); replay=db.intake({**BASE,"email":" FIXTURE-A@EXAMPLE.INVALID "})
    assert replay=={"id":l,"replay":True}
    assert db.report()["unique_fixture_leads"]==1
def conflicting_event(db):
    intake(db); held(lambda:intake(db,{**BASE,"intent":"investment"}))
def normalized_identity_same_lead(db):
    l=intake(db); assert intake(db,{**BASE,"event":"fixture-event-b","email":" FIXTURE-A@EXAMPLE.INVALID "})==l
    assert db.report()["unique_fixture_leads"]==1
def email_contact_conflict(db):
    intake(db); held(lambda:intake(db,{**BASE,"event":"fixture-event-b","contact_key":"fixture-contact-b"}))
def split_identity_conflict(db):
    intake(db); new_lead(db)
    held(lambda:intake(db,{**BASE,"event":"fixture-event-c","contact_key":"fixture-contact-b"}))
def first_touch_preserved(db):
    l=intake(db); assert intake(db,{**BASE,"event":"fixture-event-b","source":"direct"})==l
    assert db.snapshot(l)["first_source"]=="organic_search" and db.report()["first_source_counts"]=={"organic_search":1}
def changed_revision_revokes_qualification(db):
    l=intake(db); qualify(db,l); s=db.snapshot(l)
    intake(db,{**BASE,"event":"fixture-event-b","intent":"investment"})
    assert db.snapshot(l)["qualified"]==0 and db.snapshot(l)["revision"]==2
    held(lambda:db.qualify(l,s["revision"],s["digest"],True))
    held(lambda:db.claim_sync(l,s["revision"],s["digest"]))
def uncertain_sync_no_retry(db):
    l=intake(db); claim(db,l); db.mark_uncertain(l)
    reopened=Ledger(db.path); held(lambda:claim(reopened,l))
    held(lambda:intake(reopened,{**BASE,"event":"fixture-event-b","intent":"investment"}))
    reopened.confirm_sync(l,obs(reopened,l))
    assert reopened.snapshot(l)["crm_state"]=="confirmed"
def claim_crash_no_retry(db):
    l=intake(db); claim(db,l); reopened=Ledger(db.path)
    held(lambda:claim(reopened,l))
    reopened.confirm_sync(l,obs(reopened,l)); assert reopened.snapshot(l)["crm_state"]=="confirmed"
def acknowledgement_not_sync(db):
    l=intake(db); claim(db,l)
    held(lambda:db.confirm_sync(l,{**obs(db,l),"independentReadback":False}))
    assert db.report()["confirmed_fixture_crm"]==0
def wrong_sync_readback(db):
    l=intake(db); claim(db,l)
    for change in ({"digest":"0"*64},{"revision":2},{"lead_id":"fixture-lead-other"}):
        held(lambda:db.confirm_sync(l,{**obs(db,l),**change}))
    assert db.snapshot(l)["crm_state"]=="in_flight"
def duplicate_crm_id(db):
    l=intake(db); sync(db,l)
    other=new_lead(db); claim(db,other)
    held(lambda:db.confirm_sync(other,obs(db,other)))
    assert db.report()["confirmed_fixture_crm"]==1
def crm_update_retains_record(db):
    l=intake(db); sync(db,l)
    intake(db,{**BASE,"event":"fixture-event-b","intent":"investment"}); claim(db,l)
    held(lambda:db.confirm_sync(l,obs(db,l,"fixture-crm-b")))
    db.confirm_sync(l,obs(db,l)); assert db.snapshot(l)["crm_id"]=="fixture-crm-a"
def unqualified_not_won(db):
    l=intake(db); sync(db,l)
    held(lambda:db.record_won(l,sale(db,l))); assert db.report()["fixture_won"]==0
def unconfirmed_not_won(db):
    l=intake(db); qualify(db,l)
    held(lambda:db.record_won(l,sale(db,l))); assert db.report()["fixture_won"]==0
def false_won_observation(db):
    l=intake(db); qualify(db,l); sync(db,l)
    held(lambda:db.record_won(l,{**sale(db,l),"stage":"open"}))
    held(lambda:db.record_won(l,{**sale(db,l),"independentReadback":False}))
    assert db.report()["fixture_won"]==0
def duplicate_won(db):
    l=full(db); held(lambda:db.record_won(l,sale(db,l)))
    assert db.report()["fixture_won"]==1
def duplicate_sale_reference(db):
    full(db); other=new_lead(db); qualify(db,other); sync(db,other,"fixture-crm-b")
    held(lambda:db.record_won(other,sale(db,other,"fixture-crm-b")))
    assert db.report()["fixture_won"]==1
def closed_lead_not_overwritten(db):
    full(db); held(lambda:intake(db,{**BASE,"event":"fixture-event-b","intent":"investment"}))
    assert db.report()["fixture_won"]==1
def concurrent_intake(db):
    barrier=Barrier(2)
    def run(i):
        other=Ledger(db.path); barrier.wait(timeout=5)
        return intake(other,{**BASE,"event":f"fixture-event-{i}"})
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(run,1),pool.submit(run,2)
        assert a.result(timeout=15)==b.result(timeout=15)
    assert db.report()["unique_fixture_leads"]==1
def concurrent_claim(db):
    l=intake(db); barrier=Barrier(2)
    def run():
        other=Ledger(db.path); barrier.wait(timeout=5)
        try: claim(other,l); return "accepted"
        except Held: return "held"
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(run),pool.submit(run)
        assert sorted([a.result(timeout=15),b.result(timeout=15)])==["accepted","held"]
def no_production_measurement(db):
    full(db); other=new_lead(db); qualify(db,other)
    r=db.report(); assert r["fixtureOnly"] is True and r["unique_fixture_leads"]==2 and r["fixture_won"]==1
    assert r["production_conversions"]==0 and r["analytics_events_sent"]==0
def main():
    cases=[valid_lifecycle,invalid_email,no_real_or_unmarked,strict_permission,unqualified_without_permission,
           missing_intent_area_timeline,review_required,exact_event_replay,conflicting_event,normalized_identity_same_lead,
           email_contact_conflict,split_identity_conflict,first_touch_preserved,changed_revision_revokes_qualification,
           uncertain_sync_no_retry,claim_crash_no_retry,acknowledgement_not_sync,wrong_sync_readback,duplicate_crm_id,
           crm_update_retains_record,unqualified_not_won,unconfirmed_not_won,false_won_observation,duplicate_won,
           duplicate_sale_reference,closed_lead_not_overwritten,concurrent_intake,concurrent_claim,no_production_measurement]
    report=[]
    for case in cases:
        with TemporaryDirectory(prefix="lead-fixture-") as folder:
            case(Ledger(Path(folder)/"fixture.sqlite"))
        report.append({"case":case.__name__,"status":"passed"})
    print(json.dumps({"scope":"Synthetic SQLite lead identity, qualification, CRM reconciliation and conversion measurement",
                      "case_count":len(report),"cases":report,"implementation_sha256":sha256(Path(__file__).with_name("lead_ledger.py").read_bytes()).hexdigest(),
                      "external_requests":0,"production_conversions":0,"analytics_events_sent":0,"production_changes":False},indent=2))
if __name__=="__main__":main()

