"""Private native n8n outbox webhook and PostgreSQL lease recovery."""
import concurrent.futures as cf
import hashlib,json,multiprocessing as mp,os,re,secrets,subprocess,tempfile,time,sys,uuid
from pathlib import Path
from check_runtime_retry_queue_native import PG,N8N,BASELINE,ENV

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-outbox-native"
from check_runtime_distributed_idempotency import worker as gateway_worker,request,raw as fixture_raw,NOW,OK
sys.path.insert(0,str(ROOT/"examples/runtime-transactional-outbox"))
from worker import FixtureWorker
PYTHON="python@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc"
WF_ID="NativeWebhook001"
EXPECTED=41
def docker(*args,data=None,env=None,ok=True,timeout=180):
    r=subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def inspect(name):return json.loads(docker("inspect",name).stdout)[0]
def main():
    os.umask(0o077)
    name="native-outbox-"+secrets.token_hex(5);net=name+"-net";pg="distributed-rate-"+secrets.token_hex(6);app=name+"-app"
    token,pwd,key,adminpw,producerpw,workerpw=[secrets.token_hex(32) for _ in range(6)]
    gateway=None;stop=None;ready=None
    checks=[];stage="startup";started=time.monotonic()
    report={"scope":"native n8n transactional outbox and fenced delivery lab","n8n_image":N8N,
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
        psql("CREATE ROLE fixture_rate LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+producerpw+"\'; CREATE ROLE fixture_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+workerpw+"\';")
        for folder in ("runtime-distributed-rate","runtime-distributed-idempotency","runtime-transactional-outbox","runtime-webhook-native","runtime-outbox-native"):
            psql((ROOT/"examples"/folder/"schema.sql").read_text())
        check("backend_receipt_role_only_function_access",lambda:psql("SELECT has_function_privilege('fixture_webhook','webhook_lab.receive_outbox(uuid,text,text,text)','EXECUTE') AND NOT has_function_privilege('fixture_webhook','webhook_lab.receive(text,text,text)','EXECUTE') AND NOT has_table_privilege('fixture_webhook','webhook_lab.receipt','INSERT') AND NOT has_table_privilege('fixture_webhook','webhook_lab.receipt','SELECT');")=="t")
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
            check("worker_cannot_use_simulated_destination",lambda:psql("SELECT NOT has_function_privilege('fixture_worker','rate_lab.apply_fixture(uuid)','EXECUTE') AND NOT has_table_privilege('fixture_worker','webhook_lab.receipt','INSERT');")=="t")
            def advance(t):psql("UPDATE rate_lab.policy SET fixture_clock="+str(t)+" WHERE id=1;")
            def rows():return json.loads(psql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM (SELECT source,event_id,state,attempts,available_at,lease_until FROM rate_lab.outbox) x;"))
            def receipts():return json.loads(psql("SELECT COALESCE(jsonb_agg(jsonb_build_object('source',source,'eventId',event_id,'bodySha256',body_sha256) ORDER BY source,event_id),'[]') FROM webhook_lab.receipt;"))
            def native(payload,header=True,wrong=False):
                r=docker("run","--rm","-i","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                    "--mount",f"type=bind,source={ROOT},target=/lab,readonly",PYTHON,"python","-B","/lab/examples/runtime-outbox-native/client.py",
                    data=json.dumps({"server":app,"secret":token,"payload":payload,"header":header,"wrong":wrong}).encode(),ok=False,timeout=40)
                if r.returncode:raise RuntimeError("private client failed")
                return json.loads(r.stdout)
            def payload(job):return {"fixtureOnly":True,"source":job["source"],"eventId":job["eventId"],"bodySha256":job["digest"],"leaseToken":job["token"]}
            def expected(job,status):return {"http":200,"result":{"status":status,"source":job["source"],"eventId":job["eventId"],"bodySha256":job["digest"]}}
            def readiness():
                probe={"fixtureOnly":True,"source":"crm","eventId":"probe","bodySha256":"a"*64,"leaseToken":str(uuid.uuid4())}
                for _ in range(30):
                    r=native(probe,header=False)
                    if r["http"] in (401,403):return True
                    time.sleep(1)
                return False
            check("native_header_auth_ready",readiness)
            ctx=mp.get_context("spawn");ready=ctx.Queue();stop=ctx.Event()
            keys={(s,k):secrets.token_bytes(32) for s,k in [("crm","a"),("seo","a"),("support","a")]}
            gateway=ctx.Process(target=gateway_worker,args=(str(root/"unused"),keys,pg,producerpw,ready,stop));gateway.start()
            pid,address=ready.get(timeout=10)
            w1=FixtureWorker(pg,workerpw);w2=FixtureWorker(pg,workerpw)
            def req(event,source="crm"):return request(address,keys,event,source=source)
            def state_of(event,state,attempt):return any(x["event_id"]==event and x["state"]==state and x["attempts"]==attempt for x in rows())
            check("authenticated_ingress_creates_native_outbox_job",lambda:req("ack-loss")==OK and len(rows())==1 and state_of("ack-loss","pending",0))
            check("producer_replay_no_second_outbox_job",lambda:req("ack-loss")== (409,"event_already_received",None) and len(rows())==1)
            job=None
            def claim_race():
                nonlocal job
                with cf.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda x:x.claim(),[w1,w2]))
                actual=[x for x in r if x is not None]
                if len(actual)!=1:return False
                job=actual[0]
                return job["eventId"]=="ack-loss" and job["attempt"]==1
            check("two_worker_claims_single_native_job",claim_race)
            p=payload(job)
            check("wrong_header_no_destination_receipt",lambda:native(p,wrong=True)["http"] in (401,403) and not receipts())
            check("missing_header_no_destination_receipt",lambda:native(p,header=False)["http"] in (401,403) and not receipts())
            check("invalid_lease_token_rejected_by_code_node",lambda:native({**p,"leaseToken":"invalid"})["http"]>=400 and not receipts())
            check("unknown_valid_token_no_destination_receipt",lambda:native({**p,"leaseToken":str(uuid.uuid4())})==expected(job,"stale") and not receipts())
            check("tampered_digest_no_destination_receipt",lambda:native({**p,"bodySha256":"a"*64})==expected({**job,"digest":"a"*64},"conflict") and not receipts())
            check("finish_before_native_commit_denied",lambda:w1.finish(job,"success")=="unconfirmed" and state_of("ack-loss","leased",1))
            # Commit through actual n8n, then deliberately leave the acknowledgement unapplied.
            check("actual_native_receipt_committed",lambda:native(p)==expected(job,"inserted") and len(receipts())==1)
            advance(NOW+5);second=w2.claim()
            check("reclaimed_lease_after_discarded_ack",lambda:second["eventId"]=="ack-loss" and second["attempt"]==2 and second["token"]!=job["token"])
            check("stale_native_lease_rejected",lambda:native(p)==expected(job,"stale") and len(receipts())==1)
            check("stale_worker_cannot_complete",lambda:w1.finish(job,"success")=="stale")
            check("actual_native_replay_exact_duplicate",lambda:native(payload(second))==expected(second,"duplicate") and len(receipts())==1)
            check("native_receipt_confirmation_delivered",lambda:w2.finish(second,"success")=="delivered" and state_of("ack-loss","delivered",2))
            check("delivered_job_never_reclaimed",lambda:w1.claim() is None)
            advance(NOW+10)
            check("retry_job_enqueued",lambda:req("retry","seo")==OK)
            j=w1.claim()
            check("transient_fixture_failure_schedules_retry",lambda:j["eventId"]=="retry" and w1.finish(j,"transient")=="pending" and len(receipts())==1)
            advance(NOW+11)
            check("retry_backoff_respected",lambda:w2.claim() is None)
            advance(NOW+12);j=w2.claim()
            check("retry_native_delivery",lambda:j["attempt"]==2 and native(payload(j))==expected(j,"inserted") and w2.finish(j,"success")=="delivered" and len(receipts())==2)
            advance(NOW+20)
            check("permanent_job_enqueued",lambda:req("permanent","support")==OK)
            j=w1.claim()
            check("permanent_failure_dead_letters_without_send",lambda:j["eventId"]=="permanent" and w1.finish(j,"permanent")=="dead" and len(receipts())==2)
            check("outage_job_enqueued",lambda:req("outage")==OK)
            j=w2.claim()
            stage="stop actual native app"
            docker("stop",app)
            check("actual_native_outage_no_receipt",lambda:native(payload(j))["http"]==0 and len(receipts())==2)
            check("actual_outage_schedules_retry",lambda:w2.finish(j,"transient")=="pending")
            stage="restart actual native app"
            docker("start",app)
            check("native_app_recovers_authenticated_route",readiness)
            advance(NOW+22);j=w1.claim()
            check("recovered_native_delivery_exact_ack",lambda:j["eventId"]=="outage" and j["attempt"]==2 and native(payload(j))==expected(j,"inserted") and w1.finish(j,"success")=="delivered")
            expected_rows=[{"source":s,"eventId":e,"bodySha256":hashlib.sha256(fixture_raw(e,s)).hexdigest()} for s,e in [("crm","ack-loss"),("crm","outage"),("seo","retry")]]
            check("actual_native_receipts_exact",lambda:receipts()==expected_rows)
            check("exact_outbox_final_states",lambda:len(rows())==4 and {x["event_id"]:(x["state"],x["attempts"]) for x in rows()}=={"ack-loss":("delivered",2),"retry":("delivered",2),"permanent":("dead",1),"outage":("delivered",2)})
            check("no_simulated_effect_or_orphan_receipt",lambda:psql("SELECT count(*) FROM rate_lab.fixture_effect;")=="0" and psql("SELECT count(*) FROM rate_lab.receipt r FULL JOIN rate_lab.outbox o USING(source,event_id) WHERE r.source IS NULL OR o.source IS NULL;")=="0")
            check("native_destination_only_delivered_records",lambda:psql("SELECT count(*) FROM webhook_lab.receipt n LEFT JOIN rate_lab.outbox o USING(source,event_id) WHERE o.state IS DISTINCT FROM 'delivered';")=="0")
            report["actual_native_receipts"]=receipts();report["final_outbox"]=rows()
            stop.set();gateway.join(10)
            check("gateway_stopped_cleanly",lambda:gateway.exitcode==0)
            ready.close()
            stage="stop and unpublish disposable workflow"
            docker("rm","-f","-v",app)
            cli(state,"unpublish:workflow","--id="+WF_ID)
            cli(state,"export:workflow","--all","--output=/data/final.json")
            check("fixture_unpublished_after_rehearsal",lambda:all(not q["active"] for q in json.loads((state/"final.json").read_text())))
        report.update(status="passed",passed=len(checks),expected=EXPECTED,checks=checks,native_receipt_count=3,outbox_count=4,delivered=3,dead_lettered=1)
        assert len(checks)==EXPECTED
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=EXPECTED,checks=checks)
    finally:
        cleanup=True
        if gateway is not None and gateway.is_alive():
            stop.set();gateway.join(5)
            if gateway.is_alive():gateway.terminate();gateway.join(5)
            cleanup=not gateway.is_alive()
        for c in (app,pg):
            if docker("container","inspect",c,ok=False).returncode==0:cleanup=(docker("rm","-f","-v",c,ok=False).returncode==0) and cleanup
        if docker("network","inspect",net,ok=False).returncode==0:cleanup=(docker("network","rm",net,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup;report["elapsed_seconds"]=round(time.monotonic()-started,1)
        report["limitations"]="Actual native n8n HTTP and PostgreSQL fixture; simulated discarded acknowledgement and transient/permanent failures, actual native container outage; no external provider, real business action, multi-host transport, TLS, production acceptance or fresh security scan."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
