"""Read-only release policy assessment. Never deploys or authorizes production."""
import copy
import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/2026-12-30/n8n-exact-image-validation-final.json"
CONTROLS = ROOT / "examples/runtime-release-readiness/controls.json"
SUITES = ["atomic_storage","b2b_qualification","coverage_reporting","crawl_coverage","crm_cohort","evidence_lifecycle","organic_opportunity","raw_performance","raw_report","reply_lifecycle","strict_advisory","transfer_planning"]
CONTROLS_REQUIRED = ["production_inventory","credential_restore","postgresql_restore","connected_workflow_acceptance","network_egress","tls_and_access_control","least_privilege","monitoring_and_alerting","incident_response","approved_rto_rpo","independent_release_approval"]
SEVERITIES = {"UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"}

def assess(e, c, today):
    blockers = []
    def require(ok, code):
        if not ok:
            blockers.append(code)
    try:
        n, s, r = e["native"], e["scan"]["restricted"], e["independent_reconciliation"]
        image = n["image"]
        require(bool(re.fullmatch(r"sha256:[a-f0-9]{64}", image)) and
                image == n["scanned_image"] == s["image_id"] == c["image"] == r["report"]["image"],
                "IMAGE_IDENTITY")
        rows = n["cases"]
        require(sorted(x["suite"] for x in rows) == sorted(SUITES) and
                all(x["status"] == "passed" and x["image"] == image for x in rows) and
                n["suites_passed"] == n["suites_expected"] == len(SUITES) and
                sum(x["checks"] for x in rows) == n["checks"] == 170 and
                sum(x["assertions"] for x in rows) == n["assertions"] == 1236,
                "NATIVE_COVERAGE")
        require(r["conclusion"] == "success" and r["report"]["status"] == "evidence_reconciled" and
                r["report"]["suites"] == len(SUITES) and r["report"]["checks"] == 170 and
                r["report"]["assertions"] == 1236 and r["report"]["restricted_counts"] == s["counts"],
                "INDEPENDENT_RECONCILIATION")
        counts = s["counts"]
        actual = Counter(x["severity"] for x in s["findings"])
        require(set(counts) == SEVERITIES and set(actual) <= SEVERITIES and
                all(type(v) is int and v >= 0 and v == actual[k] for k,v in counts.items()) and
                len(s["findings"]) == s["total"] == sum(counts.values()),
                "SCAN_RECONCILIATION")
        require(counts["HIGH"] == counts["CRITICAL"] == counts["UNKNOWN"] == 0 and
                e["security_gate_step_conclusion"] == "success" and
                n["security_gate"] == e["scan"]["security_gate"] == r["report"]["security_gate"] == "passed",
                "SECURITY_GATE")
        age = (today - dt.date.fromisoformat(e["date"])).days
        require(0 <= age <= 1, "STALE_OR_FUTURE_EVIDENCE")
        require(set(c["controls"]) == set(CONTROLS_REQUIRED), "CONTROL_SET")
        for k in CONTROLS_REQUIRED:
            x = c["controls"].get(k, {})
            require(x.get("status") == "verified" and isinstance(x.get("evidence"), str) and
                    x["evidence"].startswith("https://") and len(x["evidence"]) > 12 and
                    isinstance(x.get("reviewer"), str) and bool(x["reviewer"].strip()),
                    "CONTROL:" + k)
        require(c["deployment_authorized"] is True, "NO_RELEASE_AUTHORIZATION")
    except (KeyError, TypeError, ValueError, AttributeError):
        blockers.append("MALFORMED_EVIDENCE")
    return {"decision": "NO_GO" if blockers else "ELIGIBLE_FOR_MANUAL_REVIEW",
            "blockers": blockers, "deployment_performed": False, "production_acceptance": False}

def tests(e, c):
    day = dt.date.fromisoformat(e["date"])
    assert assess(e,c,day)["decision"] == "NO_GO"
    good, controls = copy.deepcopy(e), copy.deepcopy(c)
    s = good["scan"]["restricted"]
    s["findings"] = [x for x in s["findings"] if x["severity"] not in {"HIGH","CRITICAL","UNKNOWN"}]
    for key in ("HIGH","CRITICAL","UNKNOWN"): s["counts"][key] = 0
    s["total"] = len(s["findings"])
    good["security_gate_step_conclusion"] = "success"
    good["native"]["security_gate"] = good["scan"]["security_gate"] = "passed"
    good["independent_reconciliation"]["report"]["security_gate"] = "passed"
    good["independent_reconciliation"]["report"]["restricted_counts"] = copy.deepcopy(s["counts"])
    for k in controls["controls"]: controls["controls"][k] = {"status":"verified","evidence":"https://example.invalid/synthetic","reviewer":"fixture"}
    controls["deployment_authorized"] = True
    assert assess(good,controls,day)["decision"] == "ELIGIBLE_FOR_MANUAL_REVIEW"
    def test(name, change, expected):
        a,b = copy.deepcopy(good),copy.deepcopy(controls)
        change(a,b)
        out = assess(a,b,day)
        assert out["decision"] == "NO_GO" and expected in out["blockers"], (name,out)
        return name
    passed = ["historical_no_go","synthetic_eligible_only"]
    passed += [
        test("image_mismatch",lambda a,b:b.update(image="sha256:"+"0"*64),"IMAGE_IDENTITY"),
        test("missing_suite",lambda a,b:a["native"]["cases"].pop(),"NATIVE_COVERAGE"),
        test("duplicate_suite",lambda a,b:a["native"]["cases"].append(a["native"]["cases"][0]),"NATIVE_COVERAGE"),
        test("changed_assertions",lambda a,b:a["native"].update(assertions=0),"NATIVE_COVERAGE"),
        test("missing_reconciliation",lambda a,b:a["independent_reconciliation"].update(conclusion="failure"),"INDEPENDENT_RECONCILIATION"),
        test("scan_count_mismatch",lambda a,b:a["scan"]["restricted"].update(total=0),"SCAN_RECONCILIATION"),
        test("high_finding",lambda a,b:a["scan"].update(security_gate="failed"),"SECURITY_GATE"),
        test("critical_finding",lambda a,b:a["scan"]["restricted"]["counts"].update(CRITICAL=1),"SECURITY_GATE"),
        test("missing_control",lambda a,b:b["controls"].pop("postgresql_restore"),"CONTROL_SET"),
        test("missing_review",lambda a,b:b["controls"]["credential_restore"].update(reviewer=None),"CONTROL:credential_restore"),
        test("unverified_restore",lambda a,b:b["controls"]["postgresql_restore"].update(status="unverified"),"CONTROL:postgresql_restore"),
        test("fake_approval_type",lambda a,b:b.update(deployment_authorized="true"),"NO_RELEASE_AUTHORIZATION"),
        test("malformed_input",lambda a,b:a.pop("native"),"MALFORMED_EVIDENCE"),
        test("stale_date",lambda a,b:a.update(date="2026-12-01"),"STALE_OR_FUTURE_EVIDENCE"),
        test("future_date",lambda a,b:a.update(date="2099-01-01"),"STALE_OR_FUTURE_EVIDENCE"),
    ]
    return passed

if __name__ == "__main__":
    e,c = json.loads(EVIDENCE.read_text()),json.loads(CONTROLS.read_text())
    passed = tests(e,c)
    result = assess(e,c,dt.datetime.now(dt.timezone.utc).date())
    assert result["decision"] == "NO_GO", "Historical review must not approve production"
    print(json.dumps({"regressions_passed": len(passed),"cases":passed,"assessment":result,
                      "limitations":"Evidence references and reviewer labels are structural only; manual independent verification required."},indent=2))
