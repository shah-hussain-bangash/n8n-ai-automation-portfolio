"""Positive and negative gate regression fixtures. No advisory data or network access."""
import copy,json
from datetime import datetime,timezone
from check_fresh_runtime_release_gate import validate_db,validate_scan,gate,reconcile
ID="sha256:"+"1"*64
now=datetime(2026,12,30,12,tzinfo=timezone.utc)
db={"Version":2,"UpdatedAt":"2026-12-30T08:00:00Z","DownloadedAt":"2026-12-30T09:00:00Z","NextUpdate":"2026-12-31T08:00:00Z"}
v={"VulnerabilityID":"FIXTURE-A","PkgName":"fictional","InstalledVersion":"1.0.0","Severity":"HIGH","FixedVersion":"1.0.1"}
base={"SchemaVersion":2,"ArtifactType":"container_image","Metadata":{"ImageID":ID},"Results":[{"Target":"linux","Class":"os-pkgs","Type":"alpine"},{"Target":"app","Class":"lang-pkgs","Type":"npm","Vulnerabilities":[v]}]}
checks=[]
def check(name,fn):
    assert fn(),name
    checks.append(name)
def rejected(fn):
    try:fn()
    except (ValueError,TypeError,AttributeError):return True
    return False
def alter(obj,path,value):
    o=copy.deepcopy(obj);a=o
    for p in path[:-1]:a=a[p]
    a[path[-1]]=value
    return o
def bad(name,path,value):
    check(name,lambda:rejected(lambda:validate_scan(alter(base,path,value),ID)))
check("fresh_database",lambda:validate_db(db,now))
for name,key,val in [("stale_db","UpdatedAt","2026-12-20T00:00:00Z"),("future_db","UpdatedAt","2027-01-01T00:00:00Z"),("download_before_update","DownloadedAt","2026-12-30T07:00:00Z"),("future_download","DownloadedAt","2027-01-01T00:00:00Z"),("overdue_refresh","NextUpdate","2026-12-30T07:00:00Z"),("wrong_schema","Version",1),("missing_timezone","UpdatedAt","2026-12-30T08:00:00")]:
    check(name,lambda:rejected(lambda:validate_db({**db,key:val},now)))
check("matched_scan",lambda:validate_scan(base,ID)["counts"]["HIGH"]==1)
check("high_blocks",lambda:gate(validate_scan(base,ID))=="NO_GO")
for sev,expected in [("CRITICAL","NO_GO"),("UNKNOWN","NO_GO"),("MEDIUM","SCAN_ELIGIBLE_ONLY"),("LOW","SCAN_ELIGIBLE_ONLY")]:
    check(sev.lower()+"_decision",lambda:gate(validate_scan(alter(base,["Results",1,"Vulnerabilities",0,"Severity"],sev),ID))==expected)
check("empty_findings_with_both_classes",lambda:gate(validate_scan(alter(base,["Results",1,"Vulnerabilities"],[]),ID))=="SCAN_ELIGIBLE_ONLY")
bad("wrong_image",["Metadata","ImageID"],"sha256:"+"2"*64)
bad("invalid_artifact",["ArtifactType"],"filesystem")
bad("invalid_report_schema",["SchemaVersion"],1)
bad("missing_targets",["Results"],[])
bad("missing_os_coverage",["Results"],base["Results"][1:])
bad("missing_language_coverage",["Results"],base["Results"][:1])
bad("unknown_severity_value",["Results",1,"Vulnerabilities",0,"Severity"],"UNRECOGNIZED")
bad("missing_package",["Results",1,"Vulnerabilities",0,"PkgName"],"")
bad("duplicate_finding",["Results",1,"Vulnerabilities"],[v,v])
bad("malformed_list",["Results",1,"Vulnerabilities"],{})
bad("bad_fixed_version",["Results",1,"Vulnerabilities",0,"FixedVersion"],["1.0.1"])
check("count_mismatch",lambda:rejected(lambda:gate({**validate_scan(base,ID),"total":0})))
check("negative_count",lambda:rejected(lambda:gate(alter(validate_scan(base,ID),["counts","HIGH"],-1))))
old=[{"id":"FIXTURE-A","package":"fictional","installed":"1.0.0","severity":"HIGH"}]
check("historical_persisting",lambda:len(reconcile(old,validate_scan(base,ID))["still_reported"])==1)
check("historical_absence_not_remediation",lambda:reconcile(old,validate_scan(alter(base,["Results",1,"Vulnerabilities"],[]),ID))["remediation_verified"] is False)
check("new_severe_detected",lambda:len(reconcile([],validate_scan(base,ID))["new_severe_tuples"])==1)
print(json.dumps({"scope":"fresh runtime release gate synthetic regression","passed":len(checks),"expected":31,"checks":checks,"production_changes":False},indent=2))
assert len(checks)==31
