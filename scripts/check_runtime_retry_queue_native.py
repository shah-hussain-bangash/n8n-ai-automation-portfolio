"""Isolated native retry queue connector and privilege rehearsal; no external jobs."""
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
DIR=ROOT/"examples/runtime-retry-queue-native"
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
    x=copy.deepcopy(w);x["id"]="RetryNative"+str(i).zfill(5);x["name"]=name;return x

def at(s):
    from datetime import datetime,timezone,timedelta
    return (datetime(2026,12,30,10,tzinfo=timezone.utc)+timedelta(seconds=s)).isoformat().replace("+00:00",".000Z")
def main():
    name="retry-native-"+secrets.token_hex(5);net=name+"-net";server=name+"-pg"
    checks=[];stage="startup";start=time.monotonic()
    report={"scope":"native n8n PostgreSQL durable retry queue and restricted role fixture lab","n8n_image":N8N,"postgres_image":PG,
            "production_changes":False,"external_effects":0}
    roles=("retry_submit","retryworkera","retryworkerb","retry_reaper","retry_recover")
    passwords={r:secrets.token_hex(32) for r in roles}
    templates={k:json.loads((DIR/(k+".json")).read_text()) for k in ("enqueue","claim","finish","expire","recover")}
    def check(label,f):
        nonlocal stage
        stage=label
        assert f()
        checks.append(label)
    def admin(sql,ok=True):
        r=docker("exec","-i",server,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=sql.encode(),ok=False)
        if ok and r.returncode:
            error=r.stderr.decode(errors="replace")
            for v in passwords.values():error=error.replace(v,"[redacted]")
            report["database_error"]=next((l[:200] for l in error.splitlines() if "ERROR:" in l),"unknown")
            raise RuntimeError("database admin statement failed")
        return r.stdout.decode().strip() if ok else r
    def denied(role,sql):
        r=admin("SET ROLE "+role+"; "+sql,ok=False)
        return r.returncode!=0 and "permission denied" in r.stderr.decode()
    def cli(folder,*args,image=N8N,expected_error=None):
        ea=[x for k,v in ENV.items() for x in ("-e",k+"="+v)]
        r=docker("run","--rm","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                 "--user",f"{os.getuid()}:{os.getgid()}","--mount",f"type=bind,source={folder},target=/data",*ea,image,*args,ok=False)
        if expected_error:
            assert r.returncode!=0 and expected_error in (r.stdout+r.stderr).decode(errors="replace"),"expected native rejection not observed"
            return None
        if r.returncode:
            report["failed_cli_command"]=args[0];report["cli_exit_code"]=r.returncode
            combined=(r.stdout+r.stderr).decode(errors="replace")
            for v in passwords.values():combined=combined.replace(v,"[redacted]")
            import re
            allowed=[l for l in combined.splitlines() if ("error" in l.lower() or "failed" in l.lower()) and not re.search("password|encryption|secret|token|credential data|connection string|data:",l,re.I)]
            if allowed:report["cli_error_hint"]=re.sub(r"[a-f0-9]{24,}","[redacted]",allowed[-1])[:200]
            raise RuntimeError("native CLI failed: "+args[0])
        return r.stdout.decode()
    def safe(w):
        assert w["active"] is False and not w.get("pinData")
        assert [n["type"] for n in w["nodes"]]==["n8n-nodes-base.manualTrigger","n8n-nodes-base.code","n8n-nodes-base.postgres"]
        assert w["nodes"][1]["parameters"]["language"]=="javaScript"
        assert w["nodes"][2]["parameters"]["query"].startswith("SELECT retry_lab.api_")
        assert "$1" in w["nodes"][2]["parameters"]["query"] and len(w["nodes"][2]["credentials"])==1
    def enq(job,mode,s):return {"job":job,"mode":mode,"at":at(s)}
    def claim(lease,s):return {"lease":lease,"at":at(s)}
    def finish(job,lease,s,kind="failure",error="timeout",outcome="not_applied"):
        return {"job":job,"lease":lease,"at":at(s),"kind":kind,"error":error,"outcome":outcome,"retryAfter":0}
    def rec(job,approval,reconciliation,s):return {"job":job,"approval":approval,"reconciliation":reconciliation,"at":at(s)}
    def exp(job,lease,worker,s):return {"job":job,"lease":lease,"worker":worker,"at":at(s)}
    # Exact published SQL and query replacements retained; only fictional seeds and worker credential references vary.
    scenarios=[
      ("enqueue","enqueue",enq("job-a","read_only",0),"A","enqueued"),
      ("enqueue_replay","enqueue",enq("job-a","read_only",0),"A","duplicate"),
      ("claim_a","claim",claim("lease-a",0),"A",{"jobId":"job-a","worker":"retryworkera","attempt":1,"generation":0}),
      ("worker_b_cannot_settle_a","finish",finish("job-a","lease-a",1,"success","none","none"),"B",("reject","stale_lease")),
      ("failure","finish",finish("job-a","lease-a",1),"A","retry_wait"),
      ("failure_replay","finish",finish("job-a","lease-a",1),"A","duplicate"),
      ("retry_not_due","claim",claim("lease-early",60),"B",None),
      ("claim_b","claim",claim("lease-b",61),"B",{"jobId":"job-a","worker":"retryworkerb","attempt":2,"generation":0}),
      ("second_failure","finish",finish("job-a","lease-b",62,error="unavailable"),"B","retry_wait"),
      ("third_claim","claim",claim("lease-c",362),"A",{"jobId":"job-a","worker":"retryworkera","attempt":3,"generation":0}),
      ("exhaustion","finish",finish("job-a","lease-c",363),"A","dead_letter"),
      ("approved_recovery","recover",rec("job-a","approval-a","confirmed_not_applied",364),"A","pending"),
      ("recovered_claim","claim",claim("lease-d",364),"B",{"jobId":"job-a","worker":"retryworkerb","attempt":1,"generation":1}),
      ("recovered_success","finish",finish("job-a","lease-d",365,"success","none","none"),"B","succeeded"),
      ("enqueue_non_idempotent","enqueue",enq("job-b","non_idempotent",400),"A","enqueued"),
      ("claim_non_idempotent","claim",claim("lease-e",400),"A",{"jobId":"job-b","worker":"retryworkera","attempt":1,"generation":0}),
      ("expiry_review","expire",exp("job-b","lease-e","retryworkera",520),"A","review_required"),
      ("unsafe_recovery","recover",rec("job-b","approval-b","safe_idempotent",521),"A",("reject","unsafe_recovery")),
      ("reconcile_applied","recover",rec("job-b","approval-b","confirmed_applied",521),"A","succeeded")]
    try:
        docker("network","create","--internal",net)
        docker("run","-d","--name",server,"--network",net,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        for _ in range(50):
            if docker("exec",server,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        report["postgres_version"]=admin("SHOW server_version;")
        check("private_internal_network_no_published_port",lambda:json.loads(docker("network","inspect",net).stdout)[0]["Internal"] and not json.loads(docker("inspect",server).stdout)[0]["HostConfig"]["PortBindings"])
        stage="install roles and exact schema"
        admin("CREATE ROLE retry_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB; GRANT CREATE ON DATABASE postgres TO retry_owner;"+
              "".join("CREATE ROLE "+r+" LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+p+"';" for r,p in passwords.items()))
        schema=(ROOT/"examples/runtime-retry-queue-postgres/schema.sql").read_bytes()
        import hashlib
        report["schema_sha256"]=hashlib.sha256(schema).hexdigest()
        admin("SET ROLE retry_owner;\n"+schema.decode())
        admin("REVOKE CREATE ON DATABASE postgres FROM retry_owner; REVOKE TEMP ON DATABASE postgres FROM PUBLIC; REVOKE CREATE ON SCHEMA public FROM PUBLIC;\n"+(DIR/"permissions.sql").read_text())
        check("nonlogin_non_superuser_owner",lambda:admin("SELECT NOT rolcanlogin AND NOT rolsuper FROM pg_roles WHERE rolname='retry_owner';")=="t")
        check("five_restricted_logins",lambda:admin("SELECT count(*) FROM pg_roles WHERE rolname IN ('retry_submit','retryworkera','retryworkerb','retry_reaper','retry_recover') AND rolcanlogin AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolinherit;")=="5")
        check("five_definer_wrappers_owned_by_owner",lambda:admin("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_roles r ON r.oid=p.proowner WHERE n.nspname='retry_lab' AND p.prosecdef AND r.rolname='retry_owner' AND p.proconfig @> ARRAY['search_path=pg_catalog, retry_lab, pg_temp'];")=="5")
        check("public_no_function_execute",lambda:admin("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE n.nspname='retry_lab' AND a.grantee=0 AND a.privilege_type='EXECUTE';")=="0")
        check("no_application_table_privileges",lambda:admin("SELECT count(*) FROM pg_roles r CROSS JOIN pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE r.rolname IN ('retry_submit','retryworkera','retryworkerb','retry_reaper','retry_recover') AND n.nspname='retry_lab' AND c.relkind='r' AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER');")=="0")
        check("worker_cannot_call_raw_claim",lambda:denied("retryworkera","SELECT retry_lab.claim('retryworkerb','lease-x',now());"))
        check("worker_cannot_call_raw_settle",lambda:denied("retryworkera","SELECT retry_lab.settle('job-a','lease-a','retryworkerb',now(),'success',NULL,NULL,0);"))
        check("worker_cannot_recover",lambda:denied("retryworkera","SELECT retry_lab.api_recover('job-a','approval-a','confirmed_applied',now());"))
        check("worker_cannot_expire",lambda:denied("retryworkerb","SELECT retry_lab.api_expire('job-a','lease-a','retryworkera',now());"))
        check("worker_cannot_enqueue",lambda:denied("retryworkera","SELECT retry_lab.api_enqueue('job-a','read_only',now());"))
        check("submit_cannot_claim",lambda:denied("retry_submit","SELECT retry_lab.api_claim('lease-a',now());"))
        check("reaper_cannot_recover",lambda:denied("retry_reaper","SELECT retry_lab.api_recover('job-a','approval-a','confirmed_applied',now());"))
        check("recovery_cannot_claim",lambda:denied("retry_recover","SELECT retry_lab.api_claim('lease-a',now());"))
        check("worker_cannot_make_schema_objects",lambda:denied("retryworkera","CREATE TABLE retry_lab.forbidden(x int);"))
        check("worker_cannot_make_temp_objects",lambda:denied("retryworkera","CREATE TEMP TABLE job(x int);"))
        stage="prepare workflow variants"
        credmeta={"retry_submit":("RetrySubmit00001","Fixture queue submit"),"retryworkera":("RetryWorker00001","Fixture queue worker A"),"retryworkerb":("RetryWorker00002","Fixture queue worker B"),"retry_reaper":("RetryReaper00001","Fixture queue reaper"),"retry_recover":("RetryRecover0001","Fixture queue recovery")}
        with tempfile.TemporaryDirectory(prefix="native-retry-queue-") as d:
            folder=Path(d);imports=folder/"imports";imports.mkdir()
            credentials=[{"id":credmeta[r][0],"name":credmeta[r][1],"type":"postgres","data":{"host":server,"port":5432,"database":"postgres","user":r,"password":p,"ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":2}} for r,p in passwords.items()]
            file=folder/"creds.json";file.write_text(json.dumps(credentials));file.chmod(0o600)
            stage="native credential bootstrap";cli(folder,"import:credentials","--input=/data/creds.json",image=BASELINE);file.unlink()
            report["credential_bootstrap_image"]=BASELINE
            version=cli(folder,"--version").strip().splitlines()[-1];assert version=="3.7.7";report["n8n_version"]=version
            prepared={}
            for k,w in templates.items():
                safe(w);prepared[w["name"]]=w
            execution=[]
            for i,(label,k,p,worker,expected) in enumerate(scenarios):
                w=variant(templates[k],100+i,"Offline native "+label);seed(w,p)
                if worker=="B":
                    w["nodes"][-1]["credentials"]["postgres"]={"id":credmeta["retryworkerb"][0],"name":credmeta["retryworkerb"][1]}
                safe(w);assert w["nodes"][-1]["parameters"]==templates[k]["nodes"][-1]["parameters"]
                prepared[w["name"]]=w;execution.append((label,w,expected))
            for i,w in enumerate(prepared.values()):(imports/f"{i}.json").write_text(json.dumps(w))
            stage="native workflow import";cli(folder,"import:workflow","--separate","--input=/data/imports")
            stage="native workflow export";cli(folder,"export:workflow","--all","--output=/data/exported.json")
            exported={w["name"]:w for w in json.loads((folder/"exported.json").read_text())}
            def roundtrip():
                if set(exported)!=set(prepared):return False
                for n,w in prepared.items():
                    v=exported[n];safe(v)
                    if round_trip_config(v)!=round_trip_config(w) or v["connections"]!=w["connections"] or v["nodes"][-1]["credentials"]!=w["nodes"][-1]["credentials"]:return False
                return True
            check("inactive_roundtrip_all_24_workflows",roundtrip)
            for label,w,expected in execution:
                stage="native_"+label
                args=("execute","--id="+exported[w["name"]]["id"],"--rawOutput")
                if isinstance(expected,tuple):
                    cli(folder,*args,expected_error=expected[1]);checks.append(stage);continue
                output=read_result(cli(folder,*args));assert output and not output.get("error") and output["lastNodeExecuted"]==w["nodes"][-1]["name"]
                assert set(output["runData"])=={n["name"] for n in w["nodes"]}
                items=output["runData"][w["nodes"][-1]["name"]][-1]["data"]["main"][0]
                assert len(items)==1
                result=items[0]["json"]["result"]
                if isinstance(expected,dict):
                    assert all(result[k]==v for k,v in expected.items()) and result["idempotencyKey"]==expected["jobId"]
                else:assert result==expected
                checks.append(stage)
            check("both_jobs_terminal",lambda:admin("SELECT count(*) FROM retry_lab.job WHERE state='succeeded';")=="2")
            check("five_attempts_unique_and_settled",lambda:admin("SELECT count(*)||','||count(DISTINCT lease_id)||','||count(finished_at) FROM retry_lab.attempt_log;")=="5,5,5")
            check("no_early_claim_record",lambda:admin("SELECT count(*) FROM retry_lab.attempt_log WHERE lease_id='lease-early';")=="0")
            check("worker_binding_persisted",lambda:admin("SELECT string_agg(worker,',' ORDER BY lease_id) FROM retry_lab.attempt_log;")=="retryworkera,retryworkerb,retryworkera,retryworkerb,retryworkera")
            check("two_dead_letters_reconciled",lambda:admin("SELECT count(*)||','||count(approval_id) FROM retry_lab.dead_letter;")=="2,2")
            check("job_a_generation_one",lambda:admin("SELECT generation||','||attempt||','||state FROM retry_lab.job WHERE job_id='job-a';")=="1,1,succeeded")
            check("job_b_resolved_without_resend",lambda:admin("SELECT generation||','||attempt||','||reason FROM retry_lab.job WHERE job_id='job-b';")=="0,1,reconciled_applied")
        report.update(status="passed",passed=len(checks),expected=43,checks=checks,native_executions=len(scenarios),expected_native_rejections=2)
        assert len(checks)==43
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=43,checks=checks)
    finally:
        cleanup=docker("rm","-f","-v",server,ok=False).returncode==0
        cleanup=(docker("network","rm",net,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup;report["elapsed_seconds"]=round(time.monotonic()-start,1)
        report["limitations"]="Fictional clock and approval IDs, private lab without TLS; no actual provider actions, live scheduling, production authentication, tenant scoping, RBAC/TLS or security acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
