"""Isolated native n8n editorial review decision test; never writes or publishes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import tempfile
from check_reliability_runtime import invoke, read_result, assert_safe, round_trip_config

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"examples/ai-editorial-topic-queue"
SOURCE=FOLDER/"workflow.json"
GATE=FOLDER/"editorial-safety-review.json"
TERMINAL="Review editorial decision"
def cases():
    batch=[{"topic":f"Fixture topic {i}","pillar":"mechanics"} for i in range(8)]
    candidate={"id":"fixture-01","topic":"Fixture Topic 0","pillar":"mechanics","content":"Synthetic draft only."}
    approval={**candidate,"status":"approved"}
    base={"fixtureOnly":True,"phase":"candidate","ledgerState":"complete","ledger":[],"candidates":batch}
    publish={"fixtureOnly":True,"phase":"publication_review","ledgerState":"complete",
             "ledger":[{"id":candidate["id"],"topic":candidate["topic"],"state":"reserved"}],
             "candidate":candidate,"approval":approval}
    model={"fixtureOnly":True,"phase":"model_error","attempt":1,"httpStatus":429}
    return [
        ("valid_batch",base,"review_reservation","candidate_batch_valid"),
        ("duplicate_prior_unicode",{**base,"ledger":[{"topic":"Ｆｉｘｔｕｒｅ—Ｔｏｐｉｃ 0","state":"queued"}]},"hold","duplicate_in_ledger"),
        ("duplicate_reserved",{**base,"ledger":[{"topic":"Fixture Topic 1","state":"reserved"}]},"hold","duplicate_in_ledger"),
        ("duplicate_batch",{**base,"candidates":[*batch[:7],{"topic":"Fixture-topic 0","pillar":"mechanics"}]},"hold","duplicate_in_batch"),
        ("incomplete_ledger",{**base,"ledgerState":"partial"},"hold","ledger_unverified"),
        ("invalid_pillar",{**base,"candidates":[*batch[:7],{"topic":"Other","pillar":"unknown"}]},"hold","invalid_batch"),
        ("wrong_batch_size",{**base,"candidates":batch[:7]},"hold","invalid_batch"),
        ("not_fixture",{**base,"fixtureOnly":False},"hold","invalid_fixture"),
        ("model_429",model,"review_retry","transient_model_error"),
        ("model_503_retry_after",{**model,"httpStatus":503,"attempt":2,"retryAfterSeconds":120},"review_retry","transient_model_error"),
        ("model_401",{**model,"httpStatus":401},"hold","nonretryable_model_error"),
        ("retry_exhausted",{**model,"attempt":3},"hold","retry_budget_exhausted"),
        ("retry_after_excess",{**model,"retryAfterSeconds":901},"hold","retry_after_requires_review"),
        ("append_uncertain",{"fixtureOnly":True,"phase":"append_error"},"reconcile","append_outcome_uncertain"),
        ("approval_matches",publish,"review_publication","exact_approval_and_reservation"),
        ("approval_missing",{**publish,"approval":None},"hold","approval_missing_or_changed"),
        ("draft_changed",{**publish,"candidate":{**candidate,"content":"Edited synthetic draft."}},"hold","approval_missing_or_changed"),
        ("already_published",{**publish,"ledger":[{"id":candidate["id"],"topic":candidate["topic"],"state":"published"}]},"hold","already_published"),
        ("reservation_missing",{**publish,"ledger":[]},"hold","reservation_unverified"),
        ("other_reservation",{**publish,"ledger":[{"id":"fixture-other","topic":candidate["topic"],"state":"reserved"}]},"hold","reservation_unverified"),
    ]

def main():
    raw=GATE.read_bytes()
    original=SOURCE.read_bytes()
    source=json.loads(raw)
    assert_safe(source)
    assert len(source["nodes"])==2
    assert source["nodes"][0]["type"]=="n8n-nodes-base.manualTrigger"
    assert source["nodes"][1]["name"]==TERMINAL
    entries=cases()
    fixture=copy.deepcopy(source)
    fixture.update(name="Editorial decision synthetic rehearsal",id="EditorialGateTest")
    seed={"name":"Seed synthetic decision cases","id":"85eda858-b24d-42f6-95d4-a5ae98ed4203",
          "type":"n8n-nodes-base.code","typeVersion":2,"position":[120,120],
          "parameters":{"jsCode":"return "+json.dumps([{"json":x} for _,x,_,_ in entries])+";"}}
    fixture["nodes"].insert(1,seed)
    fixture["connections"]["Manual Trigger"]["main"][0][0]["node"]=seed["name"]
    fixture["connections"][seed["name"]]={"main":[[{"node":TERMINAL,"type":"main","index":0}]]}
    assert_safe(fixture)
    assert fixture["nodes"][-1]==source["nodes"][-1]
    report=[]
    with tempfile.TemporaryDirectory(prefix="n8n-editorial-safety-") as folder:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=str(sock.getsockname()[1])
        env={**os.environ,"DB_TYPE":"sqlite","N8N_USER_FOLDER":folder,
             "N8N_DIAGNOSTICS_ENABLED":"false","N8N_VERSION_NOTIFICATIONS_ENABLED":"false",
             "N8N_TEMPLATES_ENABLED":"false","N8N_LOG_LEVEL":"info","N8N_RUNNERS_ENABLED":"true",
             "N8N_RUNNERS_BROKER_PORT":port,"N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS":"true",
             "NODE_FUNCTION_ALLOW_BUILTIN":"","NODE_FUNCTION_ALLOW_EXTERNAL":""}
        version=invoke(env,"--version").stdout.strip().splitlines()[-1]
        assert version=="2.50.6"
        imports=Path(folder)/"workflows.json"
        imports.write_text(json.dumps([source,fixture]))
        invoke(env,"import:workflow",f"--input={imports}")
        export=Path(folder)/"roundtrip.json"
        invoke(env,"export:workflow","--all",f"--output={export}")
        byname={x["name"]:x for x in json.loads(export.read_text())}
        for w in (source,fixture):
            out=byname[w["name"]]
            assert_safe(out)
            assert round_trip_config(w)==round_trip_config(out) and w["connections"]==out["connections"]
        def execute(w):
            result=read_result(invoke(env,"execute",f"--id={byname[w['name']]['id']}","--rawOutput").stdout)
            assert result and not result.get("error") and result.get("lastNodeExecuted")==TERMINAL
            return [item["json"] for item in result["runData"][TERMINAL][-1]["data"]["main"][0]]
        bare=execute(source)
        assert len(bare)==1 and bare[0]["decision"]=="hold" and bare[0]["reason"]=="invalid_fixture"
        assert all(bare[0][key] is False for key in ("writeEnabled","publishEnabled","automaticRetry"))
        report.append({"case":"bare_manual_trigger","status":"passed","decision":"hold","reason":"invalid_fixture"})
        output=execute(fixture)
        assert len(output)==len(entries)
        for (label,_,decision,reason), observed in zip(entries,output):
            assert (observed["decision"],observed["reason"])==(decision,reason), (label,observed)
            assert observed["fixtureOnly"] is True and observed["requiresHumanReview"] is True
            assert all(observed[key] is False for key in ("writeEnabled","publishEnabled","automaticRetry"))
            if label=="valid_batch":
                assert len(set(observed["canonicalKeys"]))==8 and observed["atomicReservationRequired"] is True
            if label=="model_429":
                assert (observed["nextAttempt"],observed["minimumDelaySeconds"])==(2,30)
            if label=="model_503_retry_after":
                assert (observed["nextAttempt"],observed["minimumDelaySeconds"])==(3,120)
            if label=="approval_matches":
                assert observed["reservationId"]=="fixture-01" and observed["independentApprovalVerificationRequired"] is True
            report.append({"case":label,"status":"passed","decision":decision,"reason":reason,
                           **{key:observed[key] for key in ("nextAttempt","minimumDelaySeconds","atomicReservationRequired","independentApprovalVerificationRequired") if key in observed}})
    assert GATE.read_bytes()==raw and SOURCE.read_bytes()==original
    print(json.dumps({"scope":"Native n8n inactive round-trip and synthetic advisory decisions; no model, spreadsheet, reservation, retry or publishing calls",
                      "n8n_version":version,"gate_sha256":hashlib.sha256(raw).hexdigest(),
                      "original_example_sha256":hashlib.sha256(original).hexdigest(),"original_example_unchanged":True,
                      "inactive_round_trip":True,"native_executions":2,"decision_case_count":len(report),
                      "all_writes_retries_and_publication_disabled":True,"cases":report},indent=2))
if __name__=="__main__":
    main()
