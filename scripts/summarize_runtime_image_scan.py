"""Reconcile like-for-like Trivy image scan reports; fail closed on missing or severe findings."""
import json
from collections import Counter
from pathlib import Path
import re
import sys

SEVERITIES = ("UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL")
VERSIONS = ("2.50.6", "3.7.7")

def summarize(folder, version):
    digest = (folder / f"{version}-digest.txt").read_text().strip()
    assert re.fullmatch(r"(?:docker\.io/)?n8nio/n8n@sha256:[0-9a-f]{64}", digest)
    report = json.loads((folder / f"{version}.json").read_text())
    assert report["ArtifactType"] == "container_image"
    assert digest in report["Metadata"]["RepoDigests"], "scan digest mismatch"
    results = report.get("Results")
    assert isinstance(results, list) and results, "missing scan targets"
    counts = Counter({s: 0 for s in SEVERITIES})
    unique = set()
    targets = []
    for target in results:
        vulnerabilities = target.get("Vulnerabilities") or []
        counts_by_severity = Counter()
        for item in vulnerabilities:
            severity = item["Severity"].upper()
            assert severity in SEVERITIES
            counts[severity] += 1
            counts_by_severity[severity] += 1
            unique.add((item["VulnerabilityID"],item["PkgName"],item["InstalledVersion"]))
        targets.append({"target":target.get("Target"),"class":target.get("Class"),
            "type":target.get("Type"),"counts":dict(counts_by_severity)})
    return {"version":version,"digest":digest,"counts":dict(counts),"total":sum(counts.values()),
        "unique_vulnerability_package_version_tuples":len(unique),"target_count":len(targets),
        "target_classes":sorted({t["class"] for t in targets if t["class"]}),"targets":targets}

def main():
    folder = Path(sys.argv[1])
    db = json.loads((folder / "db-metadata.json").read_text())
    summaries = [summarize(folder, version) for version in VERSIONS]
    base, candidate = summaries
    # Do not compare counts from different scanner/DB runs to npm audit counts.
    result = {"scope":"same Trivy version, DB snapshot, platform and scan flags on two official images",
        "scanner":"Trivy 0.77.0","advisory_db":db,"images":summaries,
        "delta_candidate_minus_baseline":{s:candidate["counts"][s]-base["counts"][s] for s in SEVERITIES},
        "candidate_high_critical_gate":"failed" if candidate["counts"]["HIGH"]+candidate["counts"]["CRITICAL"] else "passed",
        "production_acceptance":False}
    (folder / "comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    # Log digest and counts without overwhelming the hosted log with individual findings.
    compact = {**result,"images":[{k:v for k,v in row.items() if k!="targets"} for row in summaries]}
    print(json.dumps(compact,indent=2))
    return 1 if result["candidate_high_critical_gate"] == "failed" else 0

if __name__ == "__main__":
    sys.exit(main())
