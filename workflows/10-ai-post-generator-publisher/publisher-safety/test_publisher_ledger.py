"""Run deterministic synthetic ledger checks; no social platform or n8n access."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Barrier
from tempfile import TemporaryDirectory
import json
from publisher_ledger import Ledger, Held, intent_digest

NOW = 1000
BASE = {"fixtureOnly": True, "topic_id": "fixture-topic-a", "destination": "fixture-linkedin-a",
        "text": "Fictional approved draft.", "media_sha256": sha256(b"synthetic asset").hexdigest()}

def approval(intent=BASE, ident="fixture-approval-a"):
    return {"fixtureOnly": True, "approved": True, "intent_sha256": intent_digest(intent),
            "approval_id": ident, "expires_at": NOW+300}

def observation(intent=BASE, receipt="fixture-receipt-a"):
    return {"fixtureOnly":True,"independentReadback":True,"visible":True,
            "destination":intent["destination"],"topic_id":intent["topic_id"],
            "intent_sha256":intent_digest(intent),"receipt":receipt}

def held(fn):
    try:
        fn()
    except Held:
        return
    raise AssertionError("Expected fail-closed rejection")

def reserved(db):
    db.reserve(BASE,approval(),NOW)
    assert db.state(BASE)=="reserved"

def claimed(db):
    reserved(db)
    db.claim(BASE,approval(),NOW)
    assert db.state(BASE)=="in_flight"

def valid_lifecycle(db):
    claimed(db)
    db.record_attempt(BASE,"acknowledged","fixture-receipt-a")
    assert db.state(BASE)=="acknowledged"
    db.verify_readback(BASE,observation())
    assert db.state(BASE)=="verified"

def no_approval(db):
    held(lambda:db.reserve(BASE,None,NOW))
    assert db.state(BASE) is None

def string_approval(db):
    held(lambda:db.reserve(BASE,{**approval(),"approved":"true"},NOW))
    assert db.state(BASE) is None

def expire_before_claim(db):
    reserved(db)
    held(lambda:db.claim(BASE,approval(),NOW+300))
    assert db.state(BASE)=="reserved"

def modified_text(db):
    changed={**BASE,"text":"Revised fictional draft."}
    held(lambda:db.reserve(changed,approval(),NOW))
    assert db.state(changed) is None

def modified_media(db):
    changed={**BASE,"media_sha256":sha256(b"changed").hexdigest()}
    held(lambda:db.reserve(changed,approval(),NOW))
    assert db.state(changed) is None

def modified_destination(db):
    changed={**BASE,"destination":"fixture-linkedin-b"}
    held(lambda:db.reserve(changed,approval(),NOW))
    assert db.state(changed) is None

def duplicate_topic(db):
    reserved(db)
    changed={**BASE,"text":"Different fictional post"}
    held(lambda:db.reserve(changed,approval(changed,"fixture-approval-b"),NOW))
    assert db.state(BASE)=="reserved"

def duplicate_payload_other_topic(db):
    reserved(db)
    changed={**BASE,"topic_id":"fixture-topic-b"}
    held(lambda:db.reserve(changed,approval(changed,"fixture-approval-b"),NOW))
    assert db.state(changed) is None

def approval_reuse(db):
    reserved(db)
    changed={**BASE,"topic_id":"fixture-topic-b","text":"Other fictional post"}
    held(lambda:db.reserve(changed,approval(changed),NOW))
    assert db.state(changed) is None

def distinct_destination(db):
    reserved(db)
    other={**BASE,"destination":"fixture-linkedin-b"}
    db.reserve(other,approval(other,"fixture-approval-b"),NOW)
    assert db.state(other)=="reserved"

def race(fn):
    barrier=Barrier(2)
    def attempt():
        barrier.wait(timeout=5)
        try:
            fn()
            return "accepted"
        except Held:
            return "held"
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(attempt),pool.submit(attempt)
        assert sorted([a.result(timeout=15),b.result(timeout=15)])==["accepted","held"]

def concurrent_reservation(db):
    race(lambda:Ledger(db.file).reserve(BASE,approval(),NOW))
    assert db.state(BASE)=="reserved"

def concurrent_claim(db):
    reserved(db)
    race(lambda:Ledger(db.file).claim(BASE,approval(),NOW))
    assert db.state(BASE)=="in_flight"

def uncertain_no_resend(db):
    claimed(db)
    db.record_attempt(BASE,"uncertain")
    held(lambda:Ledger(db.file).claim(BASE,approval(),NOW))
    assert Ledger(db.file).state(BASE)=="uncertain"
    db.verify_readback(BASE,observation())
    assert db.state(BASE)=="verified"

def crash_after_claim(db):
    claimed(db)
    reopened=Ledger(db.file)
    held(lambda:reopened.claim(BASE,approval(),NOW))
    assert reopened.state(BASE)=="in_flight"
    reopened.verify_readback(BASE,observation())
    assert reopened.state(BASE)=="verified"

def acknowledgement_not_delivery(db):
    claimed(db)
    db.record_attempt(BASE,"acknowledged","fixture-receipt-a")
    held(lambda:db.verify_readback(BASE,{**observation(),"independentReadback":False}))
    assert db.state(BASE)=="acknowledged"

def wrong_readback(db):
    claimed(db)
    db.record_attempt(BASE,"acknowledged","fixture-receipt-a")
    for change in ({"visible":False},{"destination":"fixture-linkedin-b"},
                   {"intent_sha256":"0"*64},{"receipt":"fixture-receipt-b"},
                   {"topic_id":"fixture-topic-b"}):
        held(lambda:db.verify_readback(BASE,{**observation(),**change}))
    assert db.state(BASE)=="acknowledged"

def missing_receipt(db):
    claimed(db)
    held(lambda:db.record_attempt(BASE,"acknowledged"))
    assert db.state(BASE)=="in_flight"

def replay_after_verified(db):
    valid_lifecycle(db)
    held(lambda:db.claim(BASE,approval(),NOW))
    held(lambda:db.reserve(BASE,approval(),NOW))
    assert db.state(BASE)=="verified"

def receipt_reuse(db):
    valid_lifecycle(db)
    other={**BASE,"topic_id":"fixture-topic-b","text":"Other draft"}
    db.reserve(other,approval(other,"fixture-approval-b"),NOW)
    db.claim(other,approval(other,"fixture-approval-b"),NOW)
    held(lambda:db.record_attempt(other,"acknowledged","fixture-receipt-a"))
    assert db.state(other)=="in_flight"

def fixture_only(db):
    held(lambda:db.reserve({**BASE,"fixtureOnly":False},approval(),NOW))
    assert db.state(BASE) is None

def main():
    cases=[valid_lifecycle,no_approval,string_approval,expire_before_claim,modified_text,modified_media,
           modified_destination,duplicate_topic,duplicate_payload_other_topic,approval_reuse,
           distinct_destination,concurrent_reservation,concurrent_claim,uncertain_no_resend,
           crash_after_claim,acknowledgement_not_delivery,wrong_readback,missing_receipt,
           replay_after_verified,receipt_reuse,fixture_only]
    results=[]
    for case in cases:
        with TemporaryDirectory(prefix="publication-fixture-") as folder:
            case(Ledger(Path(folder)/"fixture.sqlite"))
        results.append({"case":case.__name__,"status":"passed"})
    path=Path(__file__).with_name("publisher_ledger.py")
    print(json.dumps({"scope":"Synthetic local SQLite transaction and simulated receipt/readback decisions; no actual platform calls",
                      "case_count":len(results),"cases":results,"implementation_sha256":sha256(path.read_bytes()).hexdigest(),
                      "network_calls":0,"production_changes":False},indent=2))
if __name__=="__main__":
    main()

