"""Extract six original high-severity findings for evidence-based remediation review."""
import json
from pathlib import Path
import sys

IMAGE = "n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"

def main():
    folder=Path(sys.argv[1])
    assert (folder/"3.7.7-digest.txt").read_text().strip()==IMAGE
    scan=json.loads((folder/"3.7.7.json").read_text())
    assert IMAGE in scan["Metadata"]["RepoDigests"]
    rows=[]
    for target in scan["Results"]:
        for item in target.get("Vulnerabilities") or []:
            if item["Severity"]=="CRITICAL":
                raise AssertionError("Unexpected critical finding")
            if item["Severity"]!="HIGH":
                continue
            rows.append({"id":item["VulnerabilityID"],"package":item["PkgName"],
                "installed":item["InstalledVersion"],"fixed":item.get("FixedVersion") or None,
                "status":item.get("Status"),"target":target["Target"],"class":target["Class"],
                "type":target["Type"],"primary_url":item.get("PrimaryURL"),
                "title":item.get("Title"),"severity":item["Severity"],
                "exposure":"not assessed; requires deployment context"})
    assert len(rows)==6, "original scan finding reconciliation failed"
    result={"scope":"existing image scan triage; no rescan or exploitability claim",
        "image":IMAGE,"high_findings":rows,"count":len(rows),
        "scanner_fixed_version_entries":sum(bool(r["fixed"]) for r in rows),
        "production_acceptance":False}
    (folder/"triage.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
