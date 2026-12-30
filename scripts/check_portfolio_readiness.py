"""Offline structural/evidence integrity gate; no provider requests or workflow execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

DATE = "2026-12-30"
EXPECTED_IDS = list(range(1, 43))
PORTFOLIO = Path(__file__).resolve().parents[1]
# Recorded remediation debt; allow only the single existing floating reference on these files.
LEGACY_SETUP_NODE_WORKFLOWS = frozenset(["b2b-qualification-native.yml","crm-backup-loopback.yml","crm-cohort-native.yml","crm-review-examples.yml","editorial-backup-examples.yml","editorial-safety-review.yml","n8n-rehearsals.yml","reliability-examples.yml","reply-lifecycle-native.yml","seo-analytics-examples.yml","seo-atomic-storage-native.yml","seo-coverage-reporting-native.yml","seo-crawl-coverage-native.yml","seo-evidence-lifecycle-native.yml","seo-organic-opportunity-native.yml","seo-raw-performance-native.yml","seo-raw-report-native.yml","seo-strict-advisory-native.yml","transfer-planning-native.yml"])

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def project_catalog(readme):
    projects = []
    for line in readme.splitlines():
        m = re.match(r"^\| (\d{2}) \| \[([^\]]+)\]\(([^)]+)\)", line)
        if not m:
            continue
        links = [dest.split("#", 1)[0] for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", line)
                 if not dest.startswith(("#", "http://", "https://"))]
        projects.append({"id": int(m[1]), "title": m[2], "doc": m[3], "file_links": links})
    return projects

def export_checks(w):
    nodes = w.get("nodes")
    return {"nonempty_nodes": isinstance(nodes, list) and bool(nodes),
            "inactive": w.get("active") is False,
            "no_pinned_data": not w.get("pinData"),
            "no_attached_node_credentials": isinstance(nodes, list) and all(not n.get("credentials") for n in nodes)}

def action_checks(raw):
    # Deliberately narrow static lint of literal repository uses declarations; not a full YAML/security parser.
    uses = re.findall(r"^\s*(?:-\s+)?uses:\s*([^\s#]+)", raw, re.M)
    uses = [v.strip("'\"") for v in uses]
    floating = [v for v in uses if not v.startswith("./") and not re.search(r"@[0-9a-fA-F]{40}$", v)]
    return {"explicit_contents_read": bool(re.search(r"^permissions:\s*\n[ \t]+contents:\s*read\b", raw, re.M)),
            "checkout_credentials_not_persisted": "actions/checkout@" not in raw or bool(re.search(r"persist-credentials:\s*false\b", raw)),
            "floating_action_references": floating}

def unapproved_floating_references(filename, refs):
    allowed = ["actions/setup-node@v4"] if filename in LEGACY_SETUP_NODE_WORKFLOWS else []
    pending = list(allowed)
    unapproved = []
    for ref in refs:
        if ref in pending:
            pending.remove(ref)
        else:
            unapproved.append(ref)
    return unapproved

def local_counts(doc):
    obj = doc.get("localCodeNode", doc)
    cases = obj.get("cases", obj.get("tests", obj.get("results", [])))
    passed = obj.get("passed")
    total = obj.get("total", (passed or 0) + obj.get("failed", 0))
    valid = (type(passed) is int and passed == total == len(cases)
             and all(not isinstance(c, dict) or c.get("passed", c.get("status") == "passed") is True for c in cases))
    sqlite = doc.get("sqlite")
    sp = 0
    if sqlite:
        sp = sqlite.get("passed", 0)
        valid = valid and sp == len(sqlite.get("cases", [])) and sqlite.get("failed") == 0 and all(c.get("status") == "passed" for c in sqlite["cases"])
    return passed, sp, valid

def evidence_checks(doc, local, source_bytes):
    n = doc.get("native_execution", doc)
    source = json.loads(source_bytes)
    fingerprint = sha256(source_bytes).hexdigest()
    local_hash = local.get("workflowSHA256", local.get("workflowSha256", local.get("hashes", {}).get("workflow.json")))
    code_hash = local.get("codeSha256")
    if code_hash:
        actual_code = sha256(source["nodes"][-1]["parameters"]["jsCode"].encode()).hexdigest()
        local_match = code_hash == actual_code == n.get("code_sha256")
    else:
        local_match = local_hash == fingerprint
    cases = n.get("cases", [])
    passed, sqlite, local_valid = local_counts(local)
    result = {"workflow_sha256_matches": n.get("workflow_sha256") == fingerprint,
              "local_fingerprint_matches": local_match,
              "native_case_counts_match": n.get("passes") == len(cases) and all(c.get("status") == "passed" for c in cases),
              "native_assertion_count_matches": n.get("assertion_count") == sum(len(c.get("assertions", {})) for c in cases),
              "local_case_counts_match": local_valid,
              "isolated_scope_declared": n.get("production_changes") is False and n.get("provider_requests", n.get("network_requests")) == 0,
              "archived_success": (doc.get("conclusion") or doc.get("source", {}).get("run_conclusion") or doc.get("source", {}).get("job_conclusion")) == "success",
              "inactive_import_recorded": bool(cases and cases[0].get("case") == "inactive_original_round_trip" and cases[0].get("inactive") is True)}
    return result, {"local_code": passed, "sqlite": sqlite, "native": n.get("passes"), "assertions": n.get("assertion_count")}

def audit(root, tree_index=None):
    existence = set(read_json(tree_index)) if tree_index else None
    exists = lambda p: p in existence if existence is not None else (root / p).is_file()
    projects = project_catalog((root / "README.md").read_text(encoding="utf-8"))
    issues = []
    if [p["id"] for p in projects] != EXPECTED_IDS:
        issues.append("project IDs not exactly 01–42")
    missing = [{"project": p["id"], "path": l} for p in projects for l in p["file_links"] if not exists(l)]
    if missing:
        issues.append("catalog file links missing")
    exports = {l for p in projects for l in p["file_links"] if l.endswith(("/workflow.json", "/editorial-safety-review.json"))}
    exports.update(str(p.relative_to(root)) for p in (root / "examples/dpd-organic-social").glob("*.json"))
    candidate_exports = set()
    suites = []
    for p in sorted((root / "docs/evidence" / DATE).glob("*-native-n8n.json")):
        doc = read_json(p)
        local_path = p.with_name(p.name.replace("-native-n8n.json", "-candidate.json"))
        source = doc.get("source_file", doc.get("workflow"))
        if not source or not (root / source).is_file() or not local_path.is_file():
            issues.append("evidence input missing: " + p.name)
            continue
        candidate_exports.add(source)
        checks, counts = evidence_checks(doc, read_json(local_path), (root / source).read_bytes())
        if not all(checks.values()):
            issues.append("evidence drift: " + p.name)
        suites.append({"evidence": str(p.relative_to(root)), "local_evidence": str(local_path.relative_to(root)),
                       "projects": doc.get("projects", [doc.get("project")]), "workflow": source,
                       "counts": counts, "checks": checks})
    if len(suites) != 12 or sorted(set(i for s in suites for i in s["projects"])) != list(range(30, 43)):
        issues.append("expected twelve follow-up suites across projects 30–42")
    checked_exports = []
    for p in sorted(exports | candidate_exports):
        workflow = read_json(root / p)
        checks = export_checks(workflow)
        if p in candidate_exports:
            checks["candidate_manual_code_only"] = all(n.get("type") in ("n8n-nodes-base.manualTrigger", "n8n-nodes-base.code") for n in workflow["nodes"])
        if not all(checks.values()):
            issues.append("export structure failed: " + p)
        checked_exports.append({"path": p, "checks": checks})
    actions = []
    for p in sorted((root / ".github/workflows").glob("*.y*ml")):
        checks = action_checks(p.read_text(encoding="utf-8"))
        if not checks["explicit_contents_read"] or not checks["checkout_credentials_not_persisted"]:
            issues.append("CI read/checkout control missing: " + p.name)
        new_refs = unapproved_floating_references(p.name, checks["floating_action_references"])
        if new_refs:
            issues.append("new unpinned CI action reference: " + p.name)
        actions.append({"path": str(p.relative_to(root)), **checks, "unapproved_floating_references": new_refs})
    if not actions:
        issues.append("no CI workflows reviewed")
    sums = {k: sum(s["counts"][k] for s in suites) for k in ("local_code", "sqlite", "native", "assertions")}
    return {"scope": "offline portfolio integrity and narrow CI configuration review; no live provider or production acceptance",
            "status": "passed" if not issues else "failed", "issues": issues,
            "project_count": len(projects), "catalog_link_occurrences": sum(len(p["file_links"]) for p in projects),
            "unique_catalog_paths": len({l for p in projects for l in p["file_links"]}), "missing_catalog_paths": missing,
            "catalog_export_count": len(exports), "additional_candidate_export_count": len(candidate_exports - exports),
            "exports": checked_exports, "suites": suites, "suite_totals": sums, "ci_workflows": actions,
            "floating_action_workflow_count": sum(bool(a["floating_action_references"]) for a in actions),
            "production_acceptance_verified": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PORTFOLIO)
    parser.add_argument("--tree-index", type=Path, help="Optional tracked-file index for a deliberately partial read-only snapshot.")
    args = parser.parse_args()
    try:
        report = audit(args.root.resolve(), args.tree_index)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status":"failed","reason":type(exc).__name__}))
        return 1
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1

if __name__ == "__main__":
    sys.exit(main())
