"""Audit inactive n8n exports and compare their bytes with the archived evidence."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/evidence/2026-12-15/portfolio-verification.json"


def graph_problems(workflow):
    nodes = workflow["nodes"]
    names = {node["name"] for node in nodes}
    problems = []
    if len(names) != len(nodes) or len({node["id"] for node in nodes}) != len(nodes):
        problems.append("Duplicate node name or ID")
    if workflow.get("active") is not False:
        problems.append("Export is not explicitly inactive")
    if workflow.get("pinData"):
        problems.append("Export includes pinned execution data")
    if any(node.get("credentials") for node in nodes):
        problems.append("Export includes credential bindings")
    for source, channels in workflow["connections"].items():
        if source not in names:
            problems.append(f"Missing connection source: {source}")
        for outputs in channels.values():
            for output in outputs:
                for edge in output or []:
                    if edge["node"] not in names:
                        problems.append(f"Missing connection target: {edge['node']}")
    return problems


def main():
    previous = json.loads(BASELINE.read_text())["workflows"]
    baseline = {f"{row['dir']}/workflow.json": row["sha256"] for row in previous}
    reports = []
    for path in sorted((ROOT / "workflows").glob("*/workflow.json")):
        relative_path = path.relative_to(ROOT).as_posix()
        body = path.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        report = {"path": relative_path, "sha256": digest}
        try:
            workflow = json.loads(body)
            report["name"] = workflow["name"]
            report["problems"] = graph_problems(workflow)
        except (ValueError, KeyError, TypeError, AttributeError):
            report["problems"] = ["Malformed workflow JSON or graph"]
        saved = baseline.get(relative_path)
        report["archived_fingerprint"] = (
            "unrecorded" if saved is None else "match" if saved == digest else "revision changed"
        )
        reports.append(report)

    removed = sorted(set(baseline) - {report["path"] for report in reports})
    failed = sum(bool(report["problems"]) for report in reports)
    print(json.dumps({
        "scope": "Static export structure and historical fingerprint comparison",
        "exports": len(reports),
        "structure_failures": failed,
        "archived_fingerprint_matches": sum(
            report["archived_fingerprint"] == "match" for report in reports
        ),
        "removed_baseline_paths": removed,
        "workflows": reports,
    }, indent=2))
    return int(bool(failed or removed or not reports))


if __name__ == "__main__":
    sys.exit(main())
