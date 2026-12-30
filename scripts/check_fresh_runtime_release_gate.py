"""Fail-closed same-run scan reconciliation; assessment is not deployment authorization."""
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

SEVERITIES=("UNKNOWN","LOW","MEDIUM","HIGH","CRITICAL")
CLASSES={"os-pkgs","lang-pkgs"}
IMAGE=re.compile(r"sha256:[0-9a-f]{64}")
DIGEST=re.compile(r"(?:docker\.io/)?n8nio/n8n@sha256:[0-9a-f]{64}")
def require(condition,message):
    if not condition:raise ValueError(message)
def timestamp(value):
    require(isinstance(value,str),"missing timestamp")
    result=datetime.fromisoformat(value.replace("Z","+00:00"))
    require(result.tzinfo is not None,"timestamp timezone missing")
    return result.astimezone(timezone.utc)
def validate_db(db,now):
    require(db.get("Version")==2,"incorrect advisory database schema")
    updated=timestamp(db.get("UpdatedAt"));downloaded=timestamp(db.get("DownloadedAt"));next_update=timestamp(db.get("NextUpdate"))
    require(now-timedelta(hours=48)<=updated<=now+timedelta(minutes=5),"stale or future advisory database")
    require(updated<=downloaded<=now+timedelta(minutes=5),"invalid advisory database download time")
    require(next_update>updated and next_update>=now-timedelta(hours=12),"advisory database refresh overdue")
    return True
def validate_scan(report,identity):
    require(isinstance(identity,str) and IMAGE.fullmatch(identity),"invalid image identity")
    require(report.get("ArtifactType")=="container_image","incorrect artifact type")
    require(report.get("Metadata",{}).get("ImageID")==identity,"scan image mismatch")
    require(report.get("SchemaVersion")==2,"incorrect scanner report schema")
    results=report.get("Results")
    require(isinstance(results,list) and results,"missing scan targets")
    classes=set();counts=Counter({s:0 for s in SEVERITIES});findings=[];seen=set()
    for target in results:
        require(isinstance(target,dict),"malformed scan target")
        target_name=target.get("Target");cls=target.get("Class");kind=target.get("Type")
        require(all(isinstance(x,str) and x for x in (target_name,cls,kind)),"missing target metadata")
        classes.add(cls)
        vulns=target.get("Vulnerabilities",[])
        if vulns is None:vulns=[]
        require(isinstance(vulns,list),"malformed vulnerability list")
        for v in vulns:
            require(isinstance(v,dict),"malformed vulnerability")
            severity=v.get("Severity");vid=v.get("VulnerabilityID");pkg=v.get("PkgName");version=v.get("InstalledVersion")
            require(severity in SEVERITIES,"unrecognized severity")
            require(all(isinstance(x,str) and x for x in (vid,pkg,version)),"incomplete finding identity")
            fixed=v.get("FixedVersion") or None
            require(fixed is None or isinstance(fixed,str),"malformed fixed version")
            # Preserve separate package occurrences; identical entries in one scan target are ambiguous.
            locator=v.get("PkgPath") or v.get("PkgID") or ""
            require(isinstance(locator,str),"malformed package location")
            key=(target_name,cls,kind,vid,pkg,version,locator)
            require(key not in seen,"duplicate finding identity")
            seen.add(key);counts[severity]+=1
            findings.append({"id":vid,"package":pkg,"installed":version,"severity":severity,"fixed":fixed,"class":cls,"type":kind})
    require(CLASSES<=classes,"OS or language package coverage missing")
    return {"image_id":identity,"counts":dict(counts),"target_count":len(results),"classes":sorted(classes),
            "total":sum(counts.values()),"severe_findings":[v for v in findings if v["severity"] in ("HIGH","CRITICAL","UNKNOWN")]}
def gate(scan):
    counts=scan["counts"]
    require(set(counts)==set(SEVERITIES) and all(type(v) is int and v>=0 for v in counts.values()),"invalid severity counts")
    require(sum(counts.values())==scan["total"],"count mismatch")
    return "NO_GO" if any(counts[k] for k in ("HIGH","CRITICAL","UNKNOWN")) else "SCAN_ELIGIBLE_ONLY"
def reconcile(original,scan):
    previous={(v["id"],v["package"],v["installed"]) for v in original if v["severity"] in ("HIGH","CRITICAL","UNKNOWN")}
    current={(v["id"],v["package"],v["installed"]) for v in scan["severe_findings"]}
    key=lambda x:{"id":x[0],"package":x[1],"installed":x[2]}
    return {"historical_tuples":len(previous),"still_reported":[key(x) for x in sorted(previous&current)],
            "not_reported_in_current_severe_findings":[key(x) for x in sorted(previous-current)],
            "new_severe_tuples":[key(x) for x in sorted(current-previous)],
            "remediation_verified":False,"note":"Absence from this scan is not proof of remediation or reachability."}
def main(folder):
    folder=Path(folder); now=datetime.now(timezone.utc)
    db=json.loads((folder/"db-metadata.json").read_text());validate_db(db,now)
    scanner=(folder/"scanner-version.txt").read_text().strip()
    require(scanner.splitlines()[0]=="Version: 0.77.0","unexpected scanner version")
    upstream=(folder/"upstream-digest.txt").read_text().strip()
    require(DIGEST.fullmatch(upstream),"upstream release digest missing")
    out={"scope":"fresh restricted and upstream runtime vulnerability scan and fail-closed release gate",
         "scanner":"Trivy 0.77.0","scan_observed_at":now.isoformat(),"db":db,"upstream_digest":upstream,
         "production_changes":False,"deployment_authorized":False,"production_acceptance":False}
    old=json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/2026-12-30/n8n-exact-image-validation-final.json").read_text())["scan"]["restricted"]["findings"]
    for name in ("restricted","upstream"):
        identity=(folder/f"{name}-id.txt").read_text().strip()
        raw=(folder/f"{name}.json").read_bytes()
        report=json.loads(raw)
        if name=="upstream":
            require(upstream in report.get("Metadata",{}).get("RepoDigests",[]),"upstream registry digest mismatch")
        scan=validate_scan(report,identity)
        scan["report_sha256"]=hashlib.sha256(raw).hexdigest()
        scan["decision"]=gate(scan)
        scan["historical_reconciliation"]=reconcile(old,scan)
        out[name]=scan
    out["same_image"]=out["restricted"]["image_id"]==out["upstream"]["image_id"]
    out["release_decision"]="NO_GO" if out["restricted"]["decision"]=="NO_GO" else "REVIEW_REQUIRED"
    out["upstream_candidate_decision"]="NO_GO" if out["upstream"]["decision"]=="NO_GO" else "REQUIRES_COMPATIBILITY_AND_APPROVAL"
    out["limitations"]="Fresh final filesystem scan only; no reachability or exploitability analysis, no upgrade execution, complete compatibility suite, live controls or production approval."
    (folder/"summary.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))
if __name__=="__main__":
    main(sys.argv[1])
