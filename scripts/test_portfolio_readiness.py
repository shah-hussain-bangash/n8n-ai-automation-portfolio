import copy
import hashlib
import json
import unittest
from check_portfolio_readiness import project_catalog, export_checks, action_checks, evidence_checks, unapproved_floating_references

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.source = {"active":False,"pinData":{},"nodes":[{"type":"n8n-nodes-base.code","parameters":{"jsCode":"return [];"}}]}
        self.raw = json.dumps(self.source).encode()
        self.digest = hashlib.sha256(self.raw).hexdigest()
        self.local = {"passed":1,"total":1,"cases":["fixture"],"workflowSHA256":self.digest}
        self.native={"workflow_sha256":self.digest,"passes":2,"assertion_count":1,"production_changes":False,
            "provider_requests":0,"conclusion":"success","cases":[
                {"case":"inactive_original_round_trip","status":"passed","inactive":True},
                {"case":"fixture","status":"passed","assertions":{"status":"ok"}}]}
    def test_catalog_fragments_ignored(self):
        p=project_catalog("| 01 | [A](workflows/a/README.md) | [E](a.json#test) · [local](#section) |")
        self.assertEqual(p[0]["file_links"],["workflows/a/README.md","a.json"])
    def test_valid_export(self):
        self.assertTrue(all(export_checks(self.source).values()))
    def test_active_export(self):
        self.assertFalse(export_checks({**self.source,"active":True})["inactive"])
    def test_pinned_data(self):
        self.assertFalse(export_checks({**self.source,"pinData":{"fixture":[]}})["no_pinned_data"])
    def test_credentials(self):
        self.assertFalse(export_checks({**self.source,"nodes":[{"credentials":{"fixture":"id"}}]})["no_attached_node_credentials"])
    def test_ci_controls(self):
        a=action_checks("permissions:\n  contents: read\nsteps:\n - uses: actions/checkout@"+"a"*40+"\n   with:\n     persist-credentials: false\n")
        self.assertTrue(a["explicit_contents_read"])
        self.assertTrue(a["checkout_credentials_not_persisted"])
        self.assertEqual(a["floating_action_references"],[])
    def test_new_floating_ref(self):
        self.assertEqual(unapproved_floating_references("new.yml",["actions/setup-node@v4"]),["actions/setup-node@v4"])
    def test_previously_grandfathered_ref_now_rejected(self):
        self.assertEqual(unapproved_floating_references("b2b-qualification-native.yml",["actions/setup-node@v4"]),["actions/setup-node@v4"])
        self.assertEqual(unapproved_floating_references("b2b-qualification-native.yml",["actions/setup-node@v4"]*2),["actions/setup-node@v4"]*2)
    def test_correct_evidence(self):
        self.assertTrue(all(evidence_checks(self.native,self.local,self.raw)[0].values()))
    def test_hash_drift(self):
        self.assertFalse(evidence_checks(self.native,self.local,self.raw+b" ")[0]["workflow_sha256_matches"])
    def test_native_assertion_count_tamper(self):
        self.assertFalse(evidence_checks({**self.native,"assertion_count":2},self.local,self.raw)[0]["native_assertion_count_matches"])
    def test_local_case_count_tamper(self):
        self.assertFalse(evidence_checks(self.native,{**self.local,"passed":2},self.raw)[0]["local_case_counts_match"])
    def test_provider_scope_not_isolated(self):
        self.assertFalse(evidence_checks({**self.native,"provider_requests":1},self.local,self.raw)[0]["isolated_scope_declared"])
    def test_failure_or_inactive_import_drift(self):
        n=copy.deepcopy(self.native);n["cases"][0]["inactive"]=False
        self.assertFalse(evidence_checks(n,self.local,self.raw)[0]["inactive_import_recorded"])
        n["cases"][1]["status"]="failed"
        self.assertFalse(evidence_checks(n,self.local,self.raw)[0]["native_case_counts_match"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
