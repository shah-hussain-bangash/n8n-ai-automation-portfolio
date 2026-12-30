"""Compare final filesystem findings on official and restricted images using the same scanner DB."""
import json
from collections import Counter
from pathlib import Path
import re
import sys

SEVERITIES=("UNKNOWN","LOW","MEDIUM","HIGH","CRITICAL")
def scan(folder,name):
    image_id=(folder/f"{name}-id.txt").read_text().strip()
    assert re.fullmatch(r"sha256:[0-9a-f]{64}",image_id)
    report=json.loads((folder/f"{name}.json").read_text())
    assert report["ArtifactType"]=="container_image"
    assert report["Metadata"]["ImageID"]==image_id
    assert report.get("Results")
    results=report["Results"]
    classes=sorted({t.get("Class") for t in results if t.get("Class")})
    assert {"os-pkgs","lang-pkgs"} <= set(classes)
    count=Counter({s:0 for s in SEVERITIES})
    findings=[]
    for target in results:
        for v in target.get("Vulnerabilities") or []:
            severity=v["Severity"].upper()
            assert severity in SEVERITIES
            count[severity]+=1
            findings.append({"id":v["VulnerabilityID"],"package":v["PkgName"],"installed":v["InstalledVersion"],"severity":severity})
    return {"image_id":image_id,"total":sum(count.values()),"counts":dict(count),"classes":classes,
            "findings":findings,"promzard_findings":sum(v["package"]=="promzard" for v in findings)}

def main():
    folder=Path(sys.argv[1])
    official,restricted=[scan(folder,k) for k in ("official","restricted")]
    result={"scope":"same-run final filesystem scans; no vulnerability exclusions or suppressions",
            "scanner":"Trivy 0.77.0","db":json.loads((folder/"db-metadata.json").read_text()),
            "official":official,"restricted":restricted,
            "delta_restricted_minus_official":{s:restricted["counts"][s]-official["counts"][s] for s in SEVERITIES},
            "promzard_absent_from_restricted_findings":restricted["promzard_findings"]==0,
            "security_gate":"failed" if restricted["counts"]["HIGH"]+restricted["counts"]["CRITICAL"] else "passed",
            "production_acceptance":False}
    (folder/"comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    # A scan without remaining HIGH/CRITICAL is necessary, not sufficient, for acceptance.
    return 0 if result["security_gate"]=="passed" else 1

if __name__=="__main__":
    sys.exit(main())
