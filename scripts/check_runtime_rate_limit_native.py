"""Disposable native rate-limited webhook and PostgreSQL integration; same inactive source workflow."""
import hashlib,json,os,re,secrets,subprocess,tempfile,time
from pathlib import Path
from check_runtime_retry_queue_native import PG,N8N,BASELINE,ENV

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-webhook-native"
PYTHON="python@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc"
WF_ID="NativeWebhook001"
def docker(*args,data=None,env=None,ok=True,timeout=180):
    r=subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def inspect(name):return json.loads(docker("inspect",name).stdout)[0]
def main():
    os.umask(0o077)
    name="native-rate-"+secrets.token_hex(5);net=name+"-net";pg=name+"-pg";app=name+"-app"
    token,pwd,key,adminpw=[secrets.token_hex(32) for _ in range(4)]
    checks=[];stage="startup";started=time.monotonic()
    report={"scope":"native n8n rate limiting and PostgreSQL receipt lab","n8n_image":N8N,
        "credential_bootstrap_image":BASELINE,"postgres_image":PG,"client_image":PYTHON,"production_changes":False,"external_effects":0}
    def check(label,fn):
        nonlocal stage
        stage=label;assert fn();checks.append(label)
    def psql(sql,ok=True):
        r=docker("exec","-i",pg,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=sql.encode(),ok=False)
        if ok and r.returncode:raise RuntimeError("database statement failed")
        return r.stdout.decode().strip() if ok else r
    def cli(folder,*args,image=N8N):
        vals={**ENV,"N8N_ENCRYPTION_KEY":key}
        ea=[v for k in vals for v in ("-e",k)]
        r=docker("run","--rm","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                 "--user",f"{os.getuid()}:{os.getgid()}","--mount",f"type=bind,source={folder},target=/data",*ea,image,*args,env={**os.environ,**vals},ok=False)
        if r.returncode:
            report["failed_cli"]=args[0];report["cli_exit_code"]=r.returncode
            # Only sanitized error-class hints, never raw output or credentials.
            lines=(r.stdout+r.stderr).decode(errors="replace").splitlines()
            safe=[l for l in lines if re.search(r"error|failed",l,re.I) and not re.search(r"password|secret|credential|token|key|encryption",l,re.I)]
            if safe:report["cli_error_hint"]=re.sub(r"[a-f0-9]{24,}","[redacted]",safe[-1])[:160]
            raise RuntimeError("native CLI failed")
        return r.stdout.decode()
    try:
        docker("network","create","--internal",net)
        check("internal_network",lambda:inspect(net)["Internal"] is True)
        docker("run","-d","--name",pg,"--network",net,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":adminpw})
        for _ in range(60):
            if docker("exec",pg,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("DB readiness timeout")
        psql("SET password_encryption='scram-sha-256'; CREATE ROLE fixture_webhook LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '"+pwd+"';")
        docker("exec","-u","postgres",pg,"sh","-c",'printf "host all all all scram-sha-256\\n" > "$PGDATA/pg_hba.fixture"; cat "$PGDATA/pg_hba.conf" >> "$PGDATA/pg_hba.fixture"; mv "$PGDATA/pg_hba.fixture" "$PGDATA/pg_hba.conf"')
        psql("SELECT pg_reload_conf();")
        psql((DIR/"schema.sql").read_text())
        check("backend_receipt_role_only_function_access",lambda:psql("SELECT has_function_privilege('fixture_webhook','webhook_lab.receive(text,text,text)','EXECUTE') AND NOT has_table_privilege('fixture_webhook','webhook_lab.receipt','INSERT') AND NOT has_table_privilege('fixture_webhook','webhook_lab.receipt','SELECT');")=="t")
        check("public_no_function_access",lambda:psql("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE n.nspname='webhook_lab' AND a.grantee=0 AND a.privilege_type='EXECUTE';")=="0")
        raw=(DIR/"workflow.json").read_bytes();w=json.loads(raw)
        check("published_source_inactive",lambda:w["active"] is False and [n["type"] for n in w["nodes"]]==["n8n-nodes-base.webhook","n8n-nodes-base.code","n8n-nodes-base.postgres"] and not w["pinData"])
        report["workflow_sha256"]=hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix="native-webhook-") as d:
            root=Path(d);state=root/"state";state.mkdir();creds=state/"creds.json";wf=state/"workflow.json";wf.write_bytes(raw)
            vals=[{"id":"NativeWebhookKey","name":"Fixture internal header","type":"httpHeaderAuth","data":{"name":"X-Fixture-Internal","value":token}},
                  {"id":"NativeWebhookDB1","name":"Fixture receipt database","type":"postgres","data":{"host":pg,"port":5432,"database":"postgres","user":"fixture_webhook","password":pwd,"ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":3}}]
            creds.write_text(json.dumps(vals));creds.chmod(0o600)
            stage="native credential bootstrap"
            try:cli(state,"import:credentials","--input=/data/creds.json",image=BASELINE)
            finally:creds.unlink(missing_ok=True)
            stage="native workflow import"
            cli(state,"import:workflow","--input=/data/workflow.json")
            cli(state,"export:workflow","--all","--output=/data/exported.json")
            exported=json.loads((state/"exported.json").read_text())
            from check_reliability_runtime import round_trip_config
            check("inactive_workflow_native_roundtrip",lambda:len(exported)==1 and exported[0]["id"]==WF_ID and not exported[0]["active"] and round_trip_config(exported[0])==round_trip_config(w) and exported[0]["connections"]==w["connections"] and all(a.get("credentials")==b.get("credentials") for a,b in zip(exported[0]["nodes"],w["nodes"])))
            stage="publish isolated fixture only"
            cli(state,"publish:workflow","--id="+WF_ID)
            # Only disposable state above is published. No production instance or credentials.
            env={**ENV,"N8N_ENCRYPTION_KEY":key,"N8N_HOST":"localhost","N8N_PORT":"5678","N8N_PROTOCOL":"http",
                 "N8N_SECURE_COOKIE":"false","N8N_PUBLIC_API_DISABLED":"true","N8N_PAYLOAD_SIZE_MAX":"1",
                 "EXECUTIONS_DATA_SAVE_ON_SUCCESS":"none","EXECUTIONS_DATA_SAVE_ON_ERROR":"none","EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS":"false",
                 "N8N_BLOCK_ENV_ACCESS_IN_NODE":"true"}
            ea=[v for k in env for v in ("-e",k)]
            docker("run","-d","--name",app,"--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                   "--user",f"{os.getuid()}:{os.getgid()}","--mount",f"type=bind,source={state},target=/data",*ea,N8N,env={**os.environ,**env})
            check("neither_backend_publishes_ports",lambda:not inspect(app)["HostConfig"]["PortBindings"] and not inspect(pg)["HostConfig"]["PortBindings"])
            stage="private connected native request suite"
            client=docker("run","--rm","-i","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                          "--mount",f"type=bind,source={ROOT},target=/lab,readonly",PYTHON,"python","-B","/lab/examples/runtime-rate-limit-native/client.py",
                          data=json.dumps({"server":app,"secret":token}).encode(),ok=False,timeout=240)
            child=json.loads(client.stdout);report["client_suite"]=child
            checks.extend(child["checks"])
            if client.returncode or child["status"]!="passed":
                stage="client: "+child.get("failed_stage","unknown");raise RuntimeError("client suite failed")
            check("actual_postgres_receipts_exact",lambda:json.loads(psql("SELECT jsonb_agg(jsonb_build_object('source',source,'eventId',event_id,'bodySha256',body_sha256) ORDER BY source,event_id) FROM webhook_lab.receipt;"))==child["expected_native_receipts"])
            check("exact_native_receipt_count",lambda:psql("SELECT count(*) FROM webhook_lab.receipt;")=="14")
            check("fixed_rejected_events_never_persisted",lambda:psql("SELECT count(*) FROM webhook_lab.receipt WHERE event_id IN ('bad','direct-unauth','direct-wrong','blocked-crm','blocked-support','rollback');")=="0")
            check("no_direct_table_write",lambda:psql("SET ROLE fixture_webhook; INSERT INTO webhook_lab.receipt VALUES('crm','forbidden','"+("1"*64)+"');",ok=False).returncode!=0)
            stage="stop and unpublish disposable workflow"
            docker("rm","-f","-v",app)
            cli(state,"unpublish:workflow","--id="+WF_ID)
            cli(state,"export:workflow","--all","--output=/data/final.json")
            check("fixture_unpublished_after_rehearsal",lambda:all(not q["active"] for q in json.loads((state/"final.json").read_text())))
        report.update(status="passed",passed=len(checks),expected=37,checks=checks)
        assert len(checks)==37
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=37,checks=checks)
    finally:
        cleanup=True
        for c in (app,pg):
            if docker("container","inspect",c,ok=False).returncode==0:cleanup=(docker("rm","-f","-v",c,ok=False).returncode==0) and cleanup
        if docker("network","inspect",net,ok=False).returncode==0:cleanup=(docker("network","rm",net,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup;report["elapsed_seconds"]=round(time.monotonic()-started,1)
        report["limitations"]="Disposable HTTP on an internal network; illustrative single-host rate policy, synthetic clock and two held connections only; no public edge, TLS, distributed rate enforcement, production capacity, production acceptance or fresh security scan."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
