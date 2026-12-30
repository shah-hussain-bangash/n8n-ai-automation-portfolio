"""Run all existing synthetic suites with bounded concurrency against one local image."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
from check_minimal_runtime_candidate import SUITES
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"raw_report":(8,25),"atomic_storage":(14,98),"b2b_qualification":(15,128),
    "coverage_reporting":(15,143),"crawl_coverage":(11,46),"crm_cohort":(14,136),
    "evidence_lifecycle":(13,54),"organic_opportunity":(13,53),"raw_performance":(13,55),
    "reply_lifecycle":(18,173),"strict_advisory":(14,102),"transfer_planning":(22,223)}

def main():
    folder=Path(sys.argv[1])
    expected_image=(folder/"restricted-id.txt").read_text().strip()
    scan=json.loads((folder/"comparison.json").read_text())
    assert scan["restricted"]["image_id"]==expected_image
    assert scan["production_acceptance"] is False
    out=folder/"native"
    out.mkdir(exist_ok=True)
    def execute(suite):
        result=subprocess.run([sys.executable,str(ROOT/"scripts/check_minimal_runtime_candidate.py"),suite,expected_image],
            capture_output=True,text=True,timeout=900)
        (out/f"{suite}.stderr.txt").write_text(result.stderr)
        if result.returncode:
            return {"suite":suite,"status":"failed","exit_code":result.returncode}
        report=json.loads(result.stdout)
        (out/f"{suite}.json").write_text(json.dumps(report,indent=2)+"\n")
        n=report["native_execution"]
        assert report["suite"]==suite and report["image"]==expected_image
        assert report["network_disabled"] and report["only_version_assertion_adapted"]
        assert report["legacy_script_sha256"]==sha256((ROOT/f"scripts/check_{suite}_runtime.py").read_bytes()).hexdigest()
        assert (n["passes"],n["assertion_count"])==EXPECTED[suite]
        return {"suite":suite,"status":"passed","image":report["image"],
            "checks":n["passes"],"assertions":n["assertion_count"],
            "workflow_sha256":n["workflow_sha256"],"legacy_script_sha256":report["legacy_script_sha256"]}
    rows=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(execute,s):s for s in SUITES}
        for future in concurrent.futures.as_completed(futures):
            suite=futures[future]
            try:
                row=future.result()
            except Exception as exc:
                row={"suite":suite,"status":"failed","error":str(exc)}
            rows.append(row)
            print(json.dumps({"suite_result":row}),flush=True)
    rows.sort(key=lambda r:r["suite"])
    passed=[r for r in rows if r["status"]=="passed"]
    report={"scope":"single-built-image security and compatibility verification, no deployment",
        "image":expected_image,"scanned_image":scan["restricted"]["image_id"],
        "suites_passed":len(passed),"suites_expected":len(SUITES),
        "checks":sum(r["checks"] for r in passed),"assertions":sum(r["assertions"] for r in passed),
        "all_suite_images_match":len(passed)==len(SUITES) and all(r["image"]==expected_image for r in passed),
        "cases":rows,"security_gate":scan["security_gate"],"production_acceptance":False}
    (folder/"exact-image-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2),flush=True)
    return 0 if len(passed)==len(SUITES) else 1

if __name__=="__main__":
    sys.exit(main())
