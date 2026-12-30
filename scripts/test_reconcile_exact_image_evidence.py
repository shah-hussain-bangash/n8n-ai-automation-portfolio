import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from reconcile_exact_image_evidence import EXPECTED,ROOT,validate,SEVERITIES

class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        (self.p/"native").mkdir()
        self.image="sha256:"+"a"*64
        self.official="sha256:"+"b"*64
        self.rows=[]
        for suite,e in EXPECTED.items():
            script=sha256((ROOT/f"scripts/check_{suite}_runtime.py").read_bytes()).hexdigest()
            native={"n8n_version":"3.7.7","production_changes":False,"provider_requests":0,
                "passes":e["checks"],"assertion_count":e["assertions"],"workflow_sha256":e["workflow_sha256"],
                "cases":[{"status":"passed","assertions":{str(i):True for i in range(e["assertions"])} if j==0 else {}} for j in range(e["checks"])]}
            self.write(f"native/{suite}.json",{"suite":suite,"image":self.image,"network_disabled":True,"only_version_assertion_adapted":True,
                "legacy_script_sha256":script,"native_execution":native})
            self.rows.append({"suite":suite,"status":"passed","image":self.image,"legacy_script_sha256":script,**e})
        self.summary={"image":self.image,"scanned_image":self.image,"production_acceptance":False,"security_gate":"failed",
            "cases":self.rows,"suites_expected":12,"suites_passed":12,"checks":170,"assertions":1236,"all_suite_images_match":True}
        self.comp={"production_acceptance":False,"security_gate":"failed"}
        for name,image,count in (("official",self.official,2),("restricted",self.image,1)):
            (self.p/f"{name}-id.txt").write_text(image+"\n")
            counts={s:count if s=="HIGH" else 0 for s in SEVERITIES}
            self.comp[name]={"image_id":image,"counts":counts,"total":count}
            self.write(f"{name}.json",{"ArtifactType":"container_image","Metadata":{"ImageID":image},
                "Results":[{"Class":"os-pkgs","Vulnerabilities":[]},{"Class":"lang-pkgs","Vulnerabilities":[{"Severity":"HIGH"}]*count}]})
        self.comp["delta_restricted_minus_official"]={s:-1 if s=="HIGH" else 0 for s in SEVERITIES}
        self.write("comparison.json",self.comp)
        self.write("exact-image-report.json",self.summary)
    def write(self,name,obj):
        (self.p/name).write_text(json.dumps(obj))
    def mutate(self,name,key,value):
        p=self.p/name
        data=json.loads(p.read_text());data[key]=value;self.write(name,data)
    def test_valid(self):
        self.assertEqual(validate(self.p)["assertions"],1236)
    def test_failed_security_is_not_evidence_failure(self):
        self.assertEqual(validate(self.p)["security_gate"],"failed")
    def test_summary_image_drift(self):
        self.mutate("exact-image-report.json","image",self.official)
        with self.assertRaises(ValueError): validate(self.p)
    def test_missing_suite(self):
        self.summary["cases"]=self.rows[:-1];self.write("exact-image-report.json",self.summary)
        with self.assertRaises(ValueError): validate(self.p)
    def test_duplicate_suite(self):
        self.summary["cases"]=self.rows[:-1]+[self.rows[0]];self.write("exact-image-report.json",self.summary)
        with self.assertRaises(ValueError): validate(self.p)
    def test_native_image_drift(self):
        self.mutate("native/raw_report.json","image",self.official)
        with self.assertRaises(ValueError): validate(self.p)
    def test_native_missing_artifact(self):
        (self.p/"native/raw_report.json").unlink()
        with self.assertRaises(ValueError): validate(self.p)
    def test_scan_count_drift(self):
        self.comp["restricted"]["counts"]["HIGH"]=0;self.write("comparison.json",self.comp)
        with self.assertRaises(ValueError): validate(self.p)
    def test_security_false_pass(self):
        self.summary["security_gate"]="passed";self.write("exact-image-report.json",self.summary)
        with self.assertRaises(ValueError): validate(self.p)
    def test_wrong_suite_workflow_hash(self):
        self.rows[0]["workflow_sha256"]="0"*64;self.write("exact-image-report.json",self.summary)
        with self.assertRaises(ValueError): validate(self.p)
    def test_wrong_summary_totals(self):
        self.mutate("exact-image-report.json","assertions",1237)
        with self.assertRaises(ValueError): validate(self.p)
    def test_production_acceptance_false(self):
        self.mutate("exact-image-report.json","production_acceptance",True)
        with self.assertRaises(ValueError): validate(self.p)

if __name__=="__main__":
    unittest.main(verbosity=2)
