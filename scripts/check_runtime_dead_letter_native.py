"""Private native n8n approval-controlled replay and operational audit."""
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
EXPECTED=44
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
    report={"scope":"native n8n dead-letter approval and audit lab","n8n_image":N8N,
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
        roles={r:secrets.token_hex(32) for r in ("requester","approver","executor","auditor")}
        for role,pw in roles.items():psql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+pw+"\';")
        for folder in ("runtime-dead-letter-review","runtime-dead-letter-native"):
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
            def rows():return json.loads(psql("SELECT COALESCE(json_agg(x ORDER BY source,event_id),'[]') FROM (SELECT source,event_id,state,attempts,replay_count,available_at,lease_until FROM rate_lab.outbox) x;"))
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
            def role_query(role,q):
                return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS",pg,"psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_"+role,"-d","postgres"],input=q.encode(),capture_output=True,timeout=8,env={**os.environ,"PGPASSWORD":roles[role],"PGOPTIONS":"-c statement_timeout=2500"})
            def scalar(role,q):
                r=role_query(role,q)
                if r.returncode:raise RuntimeError("review operation failed")
                return r.stdout.decode().strip()
            def ask(event,source="crm",action="replay",reason="dependency_recovered"):
                return "SELECT rate_lab.request_review('"+source+"','"+event+"','"+action+"','"+reason+"');"
            def decision(rid,d="approved"):return "SELECT rate_lab.decide_review('"+rid+"','"+d+"');"
            def execute(rid):return "SELECT rate_lab.execute_review('"+rid+"');"
            def audit():return json.loads(scalar("auditor","SELECT COALESCE(json_agg(x ORDER BY seq),'[]') FROM rate_lab.review_history x;"))
            def review_state(event,status,attempt,replays=0):
                return any((x["event_id"],x["state"],x["attempts"],x["replay_count"])==(event,status,attempt,replays) for x in rows())
            def dead_job(event,source="crm",send=False):
                if req(event,source)!=OK:raise RuntimeError("ingress rejected")
                job=w1.claim()
                if job["eventId"]!=event:raise RuntimeError("unexpected claim")
                if send and native(payload(job))!=expected(job,"inserted"):raise RuntimeError("native receipt failed")
                if w1.finish(job,"permanent")!="dead":raise RuntimeError("dead letter failed")
                return job
            check("audit_reader_initially_empty",lambda:audit()==[])
            check("requester_cannot_approve_or_execute",lambda:role_query("requester",decision("00000000-0000-4000-8000-000000000000")).returncode!=0 and role_query("requester",execute("00000000-0000-4000-8000-000000000000")).returncode!=0)
            check("approver_cannot_request",lambda:role_query("approver",ask("replay")).returncode!=0)
            check("operator_cannot_write_native_receipt_or_audit",lambda:all(role_query(r,"UPDATE webhook_lab.receipt SET body_sha256='"+("a"*64)+"';").returncode!=0 and role_query(r,"DELETE FROM rate_lab.review_audit;").returncode!=0 for r in roles))
            job=dead_job("replay")
            check("dead_event_has_no_native_receipt",lambda:review_state("replay","dead",1) and receipts()==[])
            check("dead_lease_cannot_deliver",lambda:native(payload(job))==expected(job,"stale") and receipts()==[])
            rid=scalar("requester",ask("replay"))
            check("review_request_audited_no_replay",lambda:len(audit())==1 and review_state("replay","dead",1))
            check("unapproved_execution_denied",lambda:scalar("executor",execute(rid))=="not_approved" and review_state("replay","dead",1))
            check("approval_only_no_dispatch",lambda:scalar("approver",decision(rid))=="approved" and review_state("replay","dead",1) and receipts()==[])
            stage="native app restart after approval"
            docker("stop",app)
            check("native_outage_preserves_approved_review",lambda:native(payload(job))["http"]==0 and review_state("replay","dead",1) and len(audit())==2)
            docker("start",app)
            check("native_app_recovers_authenticated_route",readiness)
            def race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(lambda _:scalar("executor",execute(rid)),range(2)))
                return sorted(out)==["already_used","replayed"] and review_state("replay","pending",0,1)
            check("concurrent_approved_execute_once",race)
            check("producer_replay_does_not_create_new_outbox",lambda:req("replay")== (409,"event_already_received",None) and len(rows())==1)
            recovered=w2.claim()
            check("approved_replay_gets_fresh_lease",lambda:recovered["eventId"]=="replay" and recovered["attempt"]==1 and recovered["token"]!=job["token"])
            check("prior_lease_cannot_send_even_after_replay",lambda:native(payload(job))==expected(job,"stale") and receipts()==[])
            check("approved_replay_actual_native_delivery",lambda:native(payload(recovered))==expected(recovered,"inserted") and w2.finish(recovered,"success")=="delivered" and review_state("replay","delivered",1,1))
            check("approval_never_reused",lambda:scalar("executor",execute(rid))=="already_used" and len(receipts())==1)
            advance(NOW+10)
            confirmed=dead_job("confirmed","seo",True)
            check("actual_committed_native_receipt_dead_lettered",lambda:review_state("confirmed","dead",1) and len(receipts())==2)
            check("native_receipt_blocks_replay",lambda:role_query("requester",ask("confirmed","seo")).returncode!=0 and review_state("confirmed","dead",1))
            r2=scalar("requester",ask("confirmed","seo","reconcile","verified_receipt"))
            check("native_reconcile_requires_separate_approval",lambda:scalar("executor",execute(r2))=="not_approved" and scalar("approver",decision(r2))=="approved")
            before=receipts()
            check("native_reconciliation_without_second_send",lambda:scalar("executor",execute(r2))=="reconciled" and review_state("confirmed","delivered",1) and receipts()==before and w1.claim() is None)
            check("confirmed_stale_lease_never_sends",lambda:native(payload(confirmed))==expected(confirmed,"stale") and receipts()==before)
            advance(NOW+20)
            dead_job("denied","support")
            r3=scalar("requester",ask("denied","support"))
            check("denied_review_no_native_delivery",lambda:scalar("approver",decision(r3,"rejected"))=="rejected" and scalar("executor",execute(r3))=="not_approved" and review_state("denied","dead",1) and len(receipts())==2)
            dead_job("expired","seo")
            r4=scalar("requester",ask("expired","seo"))
            check("expiring_review_approved",lambda:scalar("approver",decision(r4))=="approved")
            advance(NOW+30)
            check("expired_approval_no_native_delivery",lambda:scalar("executor",execute(r4))=="expired" and review_state("expired","dead",1) and len(receipts())==2)
            dead_job("rollback")
            r5=scalar("requester",ask("rollback"))
            check("rollback_review_approved",lambda:scalar("approver",decision(r5))=="approved")
            psql("CREATE FUNCTION rate_lab.fail_review_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.event='replayed' THEN RAISE EXCEPTION 'fixture audit failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER fail_review_audit BEFORE INSERT ON rate_lab.review_audit FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_review_audit();")
            before=audit()
            check("failed_audit_rolls_back_approved_native_replay",lambda:role_query("executor",execute(r5)).returncode!=0 and review_state("rollback","dead",1) and audit()==before and w1.claim() is None)
            psql("DROP TRIGGER fail_review_audit ON rate_lab.review_audit; DROP FUNCTION rate_lab.fail_review_audit();")
            check("recovery_consumes_approval_once",lambda:scalar("executor",execute(r5))=="replayed" and scalar("executor",execute(r5))=="already_used")
            last=w1.claim()
            check("recovered_review_native_delivery",lambda:last["eventId"]=="rollback" and native(payload(last))==expected(last,"inserted") and w1.finish(last,"success")=="delivered")
            expected_rows=[{"source":s,"eventId":e,"bodySha256":hashlib.sha256(fixture_raw(e,s)).hexdigest()} for s,e in [("crm","replay"),("crm","rollback"),("seo","confirmed")]]
            check("actual_native_receipts_exact",lambda:receipts()==expected_rows)
            check("exact_final_outbox_states",lambda:len(rows())==5 and {x["event_id"]:(x["state"],x["attempts"],x["replay_count"]) for x in rows()}=={"replay":("delivered",1,1),"confirmed":("delivered",1,0),"denied":("dead",1,0),"expired":("dead",1,0),"rollback":("delivered",1,1)})
            expected_audit={"replay":["requested","approved","replayed"],"confirmed":["requested","approved","reconciled"],"denied":["requested","rejected"],"expired":["requested","approved","expired"],"rollback":["requested","approved","replayed"]}
            def exact_audit():
                h=audit()
                return len(h)==14 and all([x["event"] for x in h if x["event_id"]==k]==v for k,v in expected_audit.items()) and all(x["actor"]==("fixture_requester" if x["event"]=="requested" else "fixture_approver" if x["event"] in ("approved","rejected") else "fixture_executor") and x["prior_attempts"]==1 for x in h)
            check("exact_native_operational_audit",exact_audit)
            check("no_simulated_effect_or_orphan_receipt",lambda:psql("SELECT count(*) FROM rate_lab.fixture_effect;")=="0" and psql("SELECT count(*) FROM rate_lab.receipt r FULL JOIN rate_lab.outbox o USING(source,event_id) WHERE r.source IS NULL OR o.source IS NULL;")=="0")
            check("native_destination_only_delivered_records",lambda:psql("SELECT count(*) FROM webhook_lab.receipt n LEFT JOIN rate_lab.outbox o USING(source,event_id) WHERE o.state IS DISTINCT FROM 'delivered';")=="0")
            report["actual_native_receipts"]=receipts();report["final_outbox"]=rows();report["review_audit"]=audit()
            stop.set();gateway.join(10)
            check("gateway_stopped_cleanly",lambda:gateway.exitcode==0)
            ready.close()
            stage="stop and unpublish disposable workflow"
            docker("rm","-f","-v",app)
            cli(state,"unpublish:workflow","--id="+WF_ID)
            cli(state,"export:workflow","--all","--output=/data/final.json")
            check("fixture_unpublished_after_rehearsal",lambda:all(not q["active"] for q in json.loads((state/"final.json").read_text())))
        report.update(status="passed",passed=len(checks),expected=EXPECTED,checks=checks,native_receipt_count=3,outbox_count=5,delivered=3,dead_lettered=2,review_requests=5,audit_entries=14,controlled_replays=2,reconciled=1)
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
        report["limitations"]="Actual native n8n receipt evidence plus simulated role-separated approvals and synthetic clock; actual container stop/restart. No actual human approval UI, external provider, production acceptance or fresh security scan."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
