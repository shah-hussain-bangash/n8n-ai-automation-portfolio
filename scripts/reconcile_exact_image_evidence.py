"""Independently reconcile exact-image scan and all archived native suite reports."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={
  "b2b_qualification": {
    "checks": 15,
    "assertions": 128,
    "workflow_sha256": "284cfaef9583c3b027626628364cdf1cfd404a5a7c42d1e6e8e2fd167d167af7"
  },
  "reply_lifecycle": {
    "checks": 18,
    "assertions": 173,
    "workflow_sha256": "c54d5d8a17663feef7275e913e868d357ee71bef9bc6d1731595028e6de27e44"
  },
  "transfer_planning": {
    "checks": 22,
    "assertions": 223,
    "workflow_sha256": "02a32fcbd115baeacab031f4e7acdc4a46aad81292ccb240d5f7cb388a8aa285"
  },
  "coverage_reporting": {
    "checks": 15,
    "assertions": 143,
    "workflow_sha256": "7c8317592b099d3d6b16818dd11f9fc77e5d73e3c79eb31b9f2f58e54d6982bf"
  },
  "organic_opportunity": {
    "checks": 13,
    "assertions": 53,
    "workflow_sha256": "1c673502aad0f2131c9288d384068a9111728b85b76eba68e77a8f1f48af1757"
  },
  "strict_advisory": {
    "checks": 14,
    "assertions": 102,
    "workflow_sha256": "7ce0ef9a1d7b799469be501ae63f29aee46f00655464a9e33b1347bd43576f26"
  },
  "raw_performance": {
    "checks": 13,
    "assertions": 55,
    "workflow_sha256": "63bc7d613ae9b0d8e9b5b016bc1c84b33ce50f6b180aa4cf5824b478e13ab5a5"
  },
  "atomic_storage": {
    "checks": 14,
    "assertions": 98,
    "workflow_sha256": "de6f5ac06d377d4bb7453ee6b40744687b6721f3c6975aade9ddb913815c777d"
  },
  "crm_cohort": {
    "checks": 14,
    "assertions": 136,
    "workflow_sha256": "58f23124098f70a9f1b5e482436171c4e43ddd56e19e88fd166d88ed4083b6fc"
  },
  "crawl_coverage": {
    "checks": 11,
    "assertions": 46,
    "workflow_sha256": "b814ae4b1c3b0dcf0bb686de4ab245af0839e04ba1f1c7ae1596de56b3def62a"
  },
  "evidence_lifecycle": {
    "checks": 13,
    "assertions": 54,
    "workflow_sha256": "387358e977139d95ca017f65606ebe49c191eb85da67810d1565600574d1d8ca"
  },
  "raw_report": {
    "checks": 8,
    "assertions": 25,
    "workflow_sha256": "ba8bde842bba2647a40c570b270996fa1a5f1172afab4d26eac72f7bb095453a"
  }
}
SEVERITIES=("UNKNOWN","LOW","MEDIUM","HIGH","CRITICAL")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def validate(folder):
    summary=load(folder/"exact-image-report.json")
    comparison=load(folder/"comparison.json")
    image=(folder/"restricted-id.txt").read_text().strip()
    require(bool(re.fullmatch(r"sha256:[0-9a-f]{64}",image)),"invalid image ID")
    require(summary["image"]==summary["scanned_image"]==image==comparison["restricted"]["image_id"],"image identity mismatch")
    require(summary["production_acceptance"] is False and comparison["production_acceptance"] is False,"production acceptance not supported")
    for name in ("official","restricted"):
        document=load(folder/f"{name}.json")
        image_id=(folder/f"{name}-id.txt").read_text().strip()
        require(document["ArtifactType"]=="container_image" and document["Metadata"]["ImageID"]==image_id==comparison[name]["image_id"],f"{name} scan identity mismatch")
        targets=document["Results"]
        require({"os-pkgs","lang-pkgs"}.issubset({t.get("Class") for t in targets}),f"{name} scan coverage missing")
        counts=Counter({k:0 for k in SEVERITIES})
        for target in targets:
            for row in target.get("Vulnerabilities") or []:
                severity=row["Severity"].upper()
                require(severity in SEVERITIES,"unknown severity")
                counts[severity]+=1
        require(dict(counts)==comparison[name]["counts"] and sum(counts.values())==comparison[name]["total"],f"{name} scan counts inconsistent")
    delta={s:comparison["restricted"]["counts"][s]-comparison["official"]["counts"][s] for s in SEVERITIES}
    require(delta==comparison["delta_restricted_minus_official"],"scan delta mismatch")
    security="failed" if comparison["restricted"]["counts"]["HIGH"]+comparison["restricted"]["counts"]["CRITICAL"] else "passed"
    require(summary["security_gate"]==comparison["security_gate"]==security,"security gate mismatch")
    cases=summary["cases"]
    require(len(cases)==len(EXPECTED) and {r["suite"] for r in cases}==set(EXPECTED),"missing or duplicate suite")
    require({p.stem for p in (folder/"native").glob("*.json")}==set(EXPECTED),"native artifact set mismatch")
    rows=[]
    for case in cases:
        suite=case["suite"]
        expected=EXPECTED[suite]
        report=load(folder/"native"/f"{suite}.json")
        native=report["native_execution"]
        require(case["status"]=="passed" and report["suite"]==suite,"suite not passed")
        require(case["image"]==report["image"]==image,"suite image mismatch")
        require(report["network_disabled"] is True and report["only_version_assertion_adapted"] is True,"isolation/adaptation mismatch")
        require(native["n8n_version"]=="3.7.7" and native["production_changes"] is False and native.get("provider_requests",native.get("network_requests"))==0,"native execution scope mismatch")
        require(case["legacy_script_sha256"]==report["legacy_script_sha256"]==sha256((ROOT/f"scripts/check_{suite}_runtime.py").read_bytes()).hexdigest(),"legacy script fingerprint mismatch")
        require(case["workflow_sha256"]==native["workflow_sha256"]==expected["workflow_sha256"],"historical workflow fingerprint mismatch")
        tests=native["cases"]
        require(len(tests)==native["passes"]==case["checks"]==expected["checks"] and all(t["status"]=="passed" for t in tests),"native check count mismatch")
        require(sum(len(t.get("assertions",{})) for t in tests)==native["assertion_count"]==case["assertions"]==expected["assertions"],"assertion count mismatch")
        rows.append({"suite":suite,"image":image,**expected})
    checks=sum(r["checks"] for r in rows)
    assertions=sum(r["assertions"] for r in rows)
    require(summary["suites_expected"]==summary["suites_passed"]==len(rows)==12,"suite total mismatch")
    require(summary["checks"]==checks==170 and summary["assertions"]==assertions==1236,"native total mismatch")
    require(summary["all_suite_images_match"] is True,"summary identity check not passed")
    return {"status":"evidence_reconciled","image":image,"suites":len(rows),"checks":checks,"assertions":assertions,
            "security_gate":security,"official_counts":comparison["official"]["counts"],
            "restricted_counts":comparison["restricted"]["counts"],"production_acceptance":False,"cases":rows}

def main():
    result=validate(Path(sys.argv[1]))
    print(json.dumps(result,indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
