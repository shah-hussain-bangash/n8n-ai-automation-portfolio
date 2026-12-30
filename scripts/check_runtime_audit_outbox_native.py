"""Isolated native PostgreSQL connector and privilege rehearsal; no real notifications."""
import copy
import json
import os
import secrets
import subprocess
import tempfile
import time
from pathlib import Path
from check_reliability_runtime import read_result, round_trip_config

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-audit-outbox-native"
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
N8N="n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
BASELINE="n8nio/n8n@sha256:ef1beab04097e3200cc9a595b23ae98aa8922da6b1ee63908482eaae139ab0df"
ENV=dict(HOME="/data",N8N_USER_FOLDER="/data",DB_TYPE="sqlite",N8N_DIAGNOSTICS_ENABLED="false",
 N8N_VERSION_NOTIFICATIONS_ENABLED="false",N8N_TEMPLATES_ENABLED="false",N8N_RUNNERS_ENABLED="true",
 N8N_RUNNERS_MODE="internal",NODE_FUNCTION_ALLOW_BUILTIN="",NODE_FUNCTION_ALLOW_EXTERNAL="",
 N8N_RUNNERS_INSECURE_MODE="false",N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true",N8N_COMMUNITY_PACKAGES_ENABLED="false")
def run(args,data=None,env=None,ok=True):
    r=subprocess.run(args,input=data,capture_output=True,env=env,timeout=180)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def docker(*args,**kw):return run(["docker",*args],**kw)
def seed(w,p):w["nodes"][1]["parameters"]["jsCode"]="return [{json:"+json.dumps(p,separators=(",",":"))+"}];"
def variant(w,i,name):
    x=copy.deepcopy(w);x["id"]="AuditNative"+str(i).zfill(5);x["name"]=name;return x

def main():
    name="audit-native-"+secrets.token_hex(5);net=name+"-net";server=name+"-pg"
    checks=[];stage="startup";start=time.monotonic()
    report={"scope":"native n8n PostgreSQL connector and least-privilege fixture lab","n8n_image":N8N,"postgres_image":PG,
            "production_changes":False,"notifications_sent":0}
    ingest=json.loads((DIR/"ingest.json").read_text());dispatch=json.loads((DIR/"dispatch.json").read_text())
    original=json.loads((ROOT/"examples/runtime-incident-monitoring/workflow.json").read_text())
    def check(label,condition):
        nonlocal stage
        stage=label
        assert condition
        checks.append(label)
    def admin(sql,ok=True):
        r=docker("exec","-i",server,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=sql.encode(),ok=False)
        if ok and r.returncode:
            if stage=="install schema":report["schema_error"]=r.stderr.decode(errors="replace").splitlines()[0][:200]
            raise RuntimeError("database admin statement failed")
        return r.stdout.decode().strip() if ok else r
    def denied(role,sql):
        r=admin("SET ROLE "+role+"; "+sql,ok=False)
        return r.returncode!=0 and "permission denied" in r.stderr.decode()
    def cli(folder,*args,image=N8N):
        ea=[x for k,v in ENV.items() for x in ("-e",k+"="+v)]
        r=docker("run","--rm","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                 "--user",f"{os.getuid()}:{os.getgid()}","--mount",f"type=bind,source={folder},target=/data",*ea,image,*args,ok=False)
        if r.returncode:
            report["failed_cli_command"]=args[0]
            report["cli_exit_code"]=r.returncode
            combined=(r.stdout+r.stderr).decode(errors="replace").lower()
            report["diagnostic_categories"]=[k for k in ("permission denied","enoent","credential","workflow","migration","sqlite","invalid","unknown","not found","database","policy","error","network","timeout","duplicate","syntax","cannot","no such file") if k in combined]
            # Only fixture CLI logs are used, and only a limited error line after secret-value redaction.
            import re
            for v in passwords.values():combined=combined.replace(v,"[redacted]")
            candidates=[line for line in combined.splitlines() if ("error" in line or "failed" in line) and not any(x in line for x in ("password","encryption","secret","token","credential data","data:","connection string"))]
            if candidates:report["cli_error_hint"]=re.sub(r"[a-f0-9]{24,}","[redacted]",candidates[-1])[:180]
            raise RuntimeError("native CLI failed: "+args[0])
        return r.stdout.decode()
    try:
        docker("network","create","--internal",net)
        docker("run","-d","--name",server,"--network",net,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,
               env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        for _ in range(50):
            if docker("exec",server,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        report["postgres_version"]=admin("SHOW server_version;")
        check("internal_network_no_published_database_port",json.loads(docker("network","inspect",net).stdout)[0]["Internal"] and not json.loads(docker("inspect",server).stdout)[0]["HostConfig"]["PortBindings"])
        stage="install schema"
        passwords={r:secrets.token_hex(32) for r in ("audit_ingest","audit_worker")}
        admin("CREATE ROLE audit_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB;"+
              "".join("CREATE ROLE "+r+" LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+p+"';" for r,p in passwords.items())+
              "CREATE SCHEMA audit_lab AUTHORIZATION audit_owner;")
        admin("SET ROLE audit_owner; SET search_path TO audit_lab,pg_catalog;\n"+(ROOT/"examples/runtime-audit-outbox/schema.sql").read_text())
        admin((DIR/"permissions.sql").read_text())
        check("nonlogin_non_superuser_owner",admin("SELECT NOT rolcanlogin AND NOT rolsuper FROM pg_roles WHERE rolname='audit_owner';")=="t")
        check("non_superuser_login_roles",admin("SELECT count(*) FROM pg_roles WHERE rolname IN ('audit_ingest','audit_worker') AND rolcanlogin AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole;")=="2")
        check("definer_functions_owned_by_lab_owner",admin("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_roles r ON r.oid=p.proowner WHERE n.nspname='audit_lab' AND p.prosecdef AND r.rolname='audit_owner';")=="4")
        check("ingest_cannot_read_audit_table",denied("audit_ingest","SELECT * FROM audit_lab.audit_event;"))
        check("ingest_cannot_write_outbox_directly",denied("audit_ingest","DELETE FROM audit_lab.alert_outbox;"))
        check("ingest_cannot_dispatch",denied("audit_ingest","SELECT audit_lab.claim_alert('fixture-worker-1',now());"))
        check("worker_cannot_ingest",denied("audit_worker","SELECT audit_lab.apply_batch('batch-1',0,'{}');"))
        check("worker_cannot_change_receipts",denied("audit_worker","DELETE FROM audit_lab.fixture_receiver;"))
        check("worker_cannot_create_schema_objects",denied("audit_worker","CREATE TABLE audit_lab.forbidden(x int);"))
        check("public_no_function_execute",admin("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE n.nspname='audit_lab' AND a.grantee=0 AND a.privilege_type='EXECUTE';")=="0")
        check("exact_previous_reducer",ingest["nodes"][2]["parameters"]["jsCode"]==original["nodes"][2]["parameters"]["jsCode"])
        stage="prepare native workflows"
        baseline=json.loads(ingest["nodes"][1]["parameters"]["jsCode"][len("return [{json:"):-3])
        recover=variant(ingest,3,"Offline audit recovery")
        payload={"fixtureOnly":True,"asOf":"2026-12-30T10:21:00.000Z","events":[{"id":"evt-3","service":"n8n","signal":"availability","status":"ok","at":"2026-12-30T10:21:00.000Z"}],
                 "previous":{"asOf":baseline["asOf"],"history":baseline["events"]}}
        seed(recover,payload)
        recover["nodes"][-1]["parameters"]["options"]["queryReplacement"]="={{ ['batch-2', 1, JSON.stringify($json)] }}"
        lost=variant(dispatch,4,"Offline lost acknowledgement")
        lost["nodes"].pop();lost["connections"].pop("Simulate receipt")
        retry=variant(dispatch,5,"Offline retry acknowledgement")
        seed(retry,{"worker":"fixture-worker-2","now":"2026-12-30T10:23:01.000Z"})
        resolution=variant(dispatch,6,"Offline resolution delivery")
        seed(resolution,{"worker":"fixture-worker-3","now":"2026-12-30T10:24:00.000Z"})
        workflows=[ingest,dispatch,recover,lost,retry,resolution]
        with tempfile.TemporaryDirectory(prefix="audit-native-") as d:
            folder=Path(d);imports=folder/"imports";imports.mkdir()
            credentials=[{"id":"AuditIngest00001" if role=="audit_ingest" else "AuditWorker00001",
                           "name":"Fixture audit ingest" if role=="audit_ingest" else "Fixture audit worker","type":"postgres",
                           "data":{"host":server,"port":5432,"database":"postgres","user":role,"password":pw,"ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":2}} for role,pw in passwords.items()]
            file=folder/"creds.json";file.write_text(json.dumps(credentials));file.chmod(0o600)
            stage="native credential import"
            cli(folder,"import:credentials","--input=/data/creds.json",image=BASELINE);file.unlink()
            report["credential_bootstrap_image"]=BASELINE
            for i,w in enumerate(workflows):
                assert w["active"] is False and not w.get("pinData")
                assert all(n["type"] in ("n8n-nodes-base.manualTrigger","n8n-nodes-base.code","n8n-nodes-base.postgres") for n in w["nodes"])
                (imports/f"{i}.json").write_text(json.dumps(w))
            stage="native workflow import"
            cli(folder,"import:workflow","--separate","--input=/data/imports")
            stage="native workflow export"
            cli(folder,"export:workflow","--all","--output=/data/exported.json")
            exported={w["name"]:w for w in json.loads((folder/"exported.json").read_text())}
            check("inactive_native_import_roundtrip",set(exported)=={w["name"] for w in workflows} and all(not exported[w["name"]]["active"] and round_trip_config(exported[w["name"]])==round_trip_config(w) and exported[w["name"]]["connections"]==w["connections"] for w in workflows))
            def execute(w):
                nonlocal stage
                stage="native execute "+w["name"]
                r=read_result(cli(folder,"execute","--id="+exported[w["name"]]["id"],"--rawOutput"))
                terminal=w["nodes"][-1]["name"]
                assert r and not r.get("error") and r["lastNodeExecuted"]==terminal
                return r["runData"][terminal][-1]["data"]["main"][0][0]["json"]
            check("native_ingest_commits",execute(ingest)["result"]=="committed")
            check("native_ingest_replay_noop",execute(ingest)["result"]=="duplicate")
            check("native_ingest_counts",admin("SELECT (SELECT version FROM audit_lab.audit_checkpoint)||','||(SELECT count(*) FROM audit_lab.audit_event)||','||(SELECT count(*) FROM audit_lab.alert_outbox);")=="1,2,1")
            check("native_recovery_commits",execute(recover)["result"]=="committed")
            check("native_recovery_counts",admin("SELECT (SELECT version FROM audit_lab.audit_checkpoint)||','||(SELECT count(*) FROM audit_lab.audit_event)||','||(SELECT count(*) FROM audit_lab.alert_outbox);")=="2,3,2")
            check("native_receiver_lost_ack",execute(lost)["receipt"]=="fixture-receipt-incident-evt-2:opened")
            check("lost_ack_leased_single_receipt",admin("SELECT state||','||attempts||','||(SELECT count(*) FROM audit_lab.fixture_receiver) FROM audit_lab.alert_outbox WHERE transition='opened';")=="leased,1,1")
            check("native_retry_acknowledged",execute(retry)["result"]=="sent")
            check("native_retry_dedup_receipt",admin("SELECT state||','||attempts||','||(SELECT count(*) FROM audit_lab.fixture_receiver) FROM audit_lab.alert_outbox WHERE transition='opened';")=="sent,2,1")
            check("native_resolution_delivery",execute(resolution)["result"]=="sent")
            check("native_final_outbox",admin("SELECT count(*) FROM audit_lab.alert_outbox WHERE state='sent';")=="2" and admin("SELECT count(*) FROM audit_lab.fixture_receiver;")=="2")
            stage="native_final_audit_history"
            check("native_final_audit_history",json.loads(admin("SET search_path TO audit_lab,pg_catalog; SELECT audit_lab.audit_history();"))==baseline["events"]+payload["events"])
        report.update(status="passed",passed=len(checks),expected=25,checks=checks)
        assert len(checks)==25
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=25,checks=checks)
    finally:
        cleanup=docker("rm","-f","-v",server,ok=False).returncode==0
        cleanup=(docker("network","rm",net,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup;report["elapsed_seconds"]=round(time.monotonic()-start,1)
        report["limitations"]="Fictional credentials and simulated receiver only; database TLS, production RBAC, actual provider delivery and production acceptance not tested."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
