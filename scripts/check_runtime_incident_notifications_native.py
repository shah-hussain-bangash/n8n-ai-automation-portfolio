"""Private native n8n incident notification lifecycle."""
import concurrent.futures as cf
import hashlib,json,multiprocessing as mp,os,re,secrets,subprocess,tempfile,time,sys,uuid
from pathlib import Path
from check_runtime_retry_queue_native import PG,N8N,BASELINE,ENV

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-incident-notifications-native"
from check_runtime_distributed_idempotency import worker as gateway_worker,request,raw as fixture_raw,NOW,OK
sys.path.insert(0,str(ROOT/"examples/runtime-transactional-outbox"))
from worker import FixtureWorker
PYTHON="python@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc"
WF_ID="NativeNoticeLab01"
EXPECTED=59
def docker(*args,data=None,env=None,ok=True,timeout=180):
    r=subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def inspect(name):return json.loads(docker("inspect",name).stdout)[0]
def main():
    os.umask(0o077)
    name="native-outbox-"+secrets.token_hex(5);net=name+"-net";pg="distributed-rate-"+secrets.token_hex(6);app=name+"-app"
    key,adminpw,producerpw,workerpw=[secrets.token_hex(32) for _ in range(4)]
    headers={r:secrets.token_hex(32) for r in ("reporter","monitor","notifier","sink","responder")}
    gateway=None;stop=None;ready=None
    checks=[];stage="startup";started=time.monotonic()
    report={"scope":"native n8n incident notification lifecycle lab","n8n_image":N8N,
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
        psql("SET password_encryption='scram-sha-256';")
        docker("exec","-u","postgres",pg,"sh","-c",'printf "host all all all scram-sha-256\\n" > "$PGDATA/pg_hba.fixture"; cat "$PGDATA/pg_hba.conf" >> "$PGDATA/pg_hba.fixture"; mv "$PGDATA/pg_hba.fixture" "$PGDATA/pg_hba.conf"')
        psql("SELECT pg_reload_conf();")
        psql("CREATE ROLE fixture_rate LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+producerpw+"\'; CREATE ROLE fixture_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+workerpw+"\';")
        for folder in ("runtime-distributed-rate","runtime-distributed-idempotency","runtime-transactional-outbox"):
            psql((ROOT/"examples"/folder/"schema.sql").read_text())
        roles={r:secrets.token_hex(32) for r in ("requester","approver","executor","auditor","monitor","reporter","notifier","sink","responder")}
        for role,pw in roles.items():psql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+pw+"\';")
        for folder in ("runtime-dead-letter-review","runtime-observability","runtime-incident-notifications"):
            psql((ROOT/"examples"/folder/"schema.sql").read_text())
        check("role_separation_database",lambda:psql("SELECT NOT has_function_privilege('fixture_reporter','rate_lab.claim_notification()','EXECUTE') AND NOT has_function_privilege('fixture_notifier','rate_lab.receive_notification(uuid)','EXECUTE') AND NOT has_function_privilege('fixture_sink','rate_lab.ack_incident(text,integer)','EXECUTE');")=="t")
        raw=(DIR/"workflow.json").read_bytes();w=json.loads(raw)
        check("published_source_inactive",lambda:w["active"] is False and [n["type"] for n in w["nodes"]]==["n8n-nodes-base.webhook","n8n-nodes-base.code","n8n-nodes-base.postgres"]*7 and not w["pinData"])
        report["workflow_sha256"]=hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix="native-webhook-") as d:
            root=Path(d);state=root/"state";state.mkdir();creds=state/"creds.json";wf=state/"workflow.json";wf.write_bytes(raw)
            vals=[]
            for role in ("reporter","monitor","notifier","sink","responder"):
                vals.extend([{"id":"NativeNoticeHeader"+role,"name":"Fixture notice "+role+" header","type":"httpHeaderAuth","data":{"name":"X-Fixture-Internal","value":headers[role]}},
                  {"id":"NativeNoticeDB"+role,"name":"Fixture notice "+role+" database","type":"postgres","data":{"host":pg,"port":5432,"database":"postgres","user":"fixture_"+role,"password":roles[role],"ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":3}}])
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
            def advance(t):psql("UPDATE rate_lab.policy SET fixture_clock="+str(t)+" WHERE id=1;")
            privileges={"poll":"monitor","escalate":"monitor","claim":"notifier","receive":"sink","finish":"notifier","ack":"responder","history":"reporter"}
            def native(route,payload=None,header=True,secret=None):
                r=docker("run","--rm","-i","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                    "--mount",f"type=bind,source={ROOT},target=/lab,readonly",PYTHON,"python","-B","/lab/examples/runtime-incident-notifications-native/client.py",
                    data=json.dumps({"server":app,"secret":headers[privileges[route]] if secret is None else secret,"route":route,"payload":{"fixtureOnly":True} if payload is None else payload,"header":header}).encode(),ok=False,timeout=40)
                if r.returncode:raise RuntimeError("private client failed")
                return json.loads(r.stdout)
            def result(route,**payload):
                r=native(route,{"fixtureOnly":True,**payload})
                if r["http"]!=200 or not isinstance(r["result"],dict):raise RuntimeError("native notification request failed")
                return r["result"]
            def poll():return result("poll")
            def escalate():return result("escalate")["count"]
            def claim():return result("claim")["job"]
            def receive(j):return result("receive",leaseToken=j["leaseToken"])["status"]
            def finish(j,outcome="success"):return result("finish",leaseToken=j["leaseToken"],outcome=outcome)["status"]
            def ack(kind,gen):return result("ack",kind=kind,generation=gen)["status"]
            def history():return result("history")["notifications"]
            def acks():return result("history")["acknowledgements"]
            def row(kind,gen,event):return next(x for x in history() if (x["kind"],x["generation"],x["event"])==(kind,gen,event))
            def deliver(j):return receive(j)=="received" and finish(j)=="delivered"
            def is_job(j,kind,gen,event,attempt=1):return (j["kind"],j["generation"],j["event"],j["attempt"])==(kind,gen,event,attempt)
            def readiness():
                for _ in range(30):
                    r=native("history",header=False)
                    if r["http"] in (401,403):return True
                    time.sleep(1)
                return False
            check("native_header_auth_ready",readiness)
            check("claim_requires_auth",lambda:native("claim",header=False)["http"] in (401,403))
            check("reporter_cannot_claim",lambda:native("claim",secret=headers["reporter"])["http"] in (401,403))
            check("notifier_cannot_receive",lambda:native("receive",secret=headers["notifier"])["http"] in (401,403))
            check("sink_cannot_acknowledge",lambda:native("ack",secret=headers["sink"])["http"] in (401,403))
            check("malformed_token_rejected",lambda:native("receive",{"fixtureOnly":True,"leaseToken":"not-token"})["http"]>=400)
            check("malformed_ack_rejected",lambda:native("ack",{"fixtureOnly":True,"kind":"dead_letter","generation":1.5})["http"]>=400)
            check("extra_query_rejected",lambda:native("claim",{"fixtureOnly":True,"query":"SELECT 1"})["http"]>=400)
            check("empty_queue",lambda:claim() is None and escalate()==0 and history()==[] and acks()==[])
            ctx=mp.get_context("spawn");ready=ctx.Queue();stop=ctx.Event()
            keys={(s,k):secrets.token_bytes(32) for s,k in [("crm","a"),("seo","a"),("support","a")]}
            gateway=ctx.Process(target=gateway_worker,args=(str(root/"unused"),keys,pg,producerpw,ready,stop));gateway.start()
            pid,address=ready.get(timeout=10)
            w1=FixtureWorker(pg,workerpw);w2=FixtureWorker(pg,workerpw)
            def req(event,source="crm"):return request(address,keys,event,source=source)
            def role_query(role,q):
                return subprocess.run(["docker","exec","-i","-e","PGPASSWORD","-e","PGOPTIONS",pg,"psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_"+role,"-d","postgres"],input=q.encode(),capture_output=True,timeout=8,env={**os.environ,"PGPASSWORD":roles[role],"PGOPTIONS":"-c statement_timeout=2500"})
            def scalar(role,q):
                r=role_query(role,q)
                if r.returncode:raise RuntimeError("review operation failed")
                return r.stdout.decode().strip()
            check("accepted_event",lambda:req("first")==OK)
            j=w1.claim()
            check("dead_letter_event",lambda:w1.finish(j,"permanent")=="dead")
            # Inject enqueue failure; incident transition and generation must roll back.
            psql("CREATE FUNCTION rate_lab.fail_notice() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fixture enqueue failure'; END $$; CREATE TRIGGER fail_notice BEFORE INSERT ON rate_lab.notification FOR EACH ROW EXECUTE FUNCTION rate_lab.fail_notice();")
            check("enqueue_failure_rolls_back_incident",lambda:native("poll")["http"]>=400 and psql("SELECT count(*) FROM rate_lab.alert_transition;")=="0" and psql("SELECT generation FROM rate_lab.incident WHERE kind='dead_letter';")=="0" and history()==[])
            psql("DROP TRIGGER fail_notice ON rate_lab.notification; DROP FUNCTION rate_lab.fail_notice();")
            check("atomic_open_enqueue",lambda:poll()["opened"]==1 and len(history())==1 and row("dead_letter",1,"opened")["state"]=="pending")
            check("repeat_poll_no_duplicate",lambda:poll()["opened"]==0 and len(history())==1)
            check("ack_before_confirmation_denied",lambda:ack("dead_letter",1)=="unconfirmed" and acks()==[])
            def race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(lambda _:claim(),range(2)))
            jobs=race();first=next(x for x in jobs if x is not None)
            check("concurrent_dispatch_single_claim",lambda:sum(x is not None for x in jobs)==1 and is_job(first,"dead_letter",1,"opened"))
            check("cannot_confirm_without_receipt",lambda:finish(first)=="unconfirmed")
            check("destination_accepts_once",lambda:receive(first)=="received" and receive(first)=="duplicate" and row("dead_letter",1,"opened")["received_at"]==NOW)
            advance(NOW+4)
            check("escalation_not_early",lambda:escalate()==0)
            advance(NOW+5)
            check("expired_lease_fenced",lambda:finish(first)=="stale" and receive(first)=="stale")
            second=claim()
            check("lost_ack_recovery_stable_id_new_lease",lambda:is_job(second,"dead_letter",1,"opened",2) and second["noticeId"]==first["noticeId"] and second["leaseToken"]!=first["leaseToken"] and receive(second)=="duplicate" and finish(second)=="delivered")
            def ack_race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return sorted(pool.map(lambda _:ack("dead_letter",1),range(2)))
            check("concurrent_ack_once",lambda:ack_race()==["acknowledged","already_acknowledged"] and len(acks())==1)
            check("ack_suppresses_escalation_at_deadline",lambda:escalate()==0)
            rid=scalar("requester","SELECT rate_lab.request_review('crm','first','replay','dependency_recovered');")
            check("review_replay_resolves_incident",lambda:scalar("approver","SELECT rate_lab.decide_review('"+rid+"','approved');")=="approved" and scalar("executor","SELECT rate_lab.execute_review('"+rid+"');")=="replayed" and poll()["resolved"]==1)
            j=w1.claim()
            check("recovered_business_event",lambda:w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered")
            check("resolution_enqueued_once",lambda:poll()["resolved"]==0 and len(history())==2 and deliver(claim()) and row("dead_letter",1,"resolved")["state"]=="delivered")
            check("resolved_incident_not_ackable",lambda:ack("dead_letter",1)=="stale")
            check("second_dead_letter_reopens_generation",lambda:req("second","seo")==OK and w2.finish(w2.claim(),"permanent")=="dead" and poll()["opened"]==1 and row("dead_letter",2,"opened")["state"]=="pending")
            check("prior_ack_not_inherited",lambda:ack("dead_letter",1)=="stale" and len(acks())==1)
            third=claim()
            check("transient_retry_backoff",lambda:is_job(third,"dead_letter",2,"opened") and finish(third,"transient")=="pending" and claim() is None)
            advance(NOW+6)
            check("before_retry_deadline",lambda:claim() is None)
            advance(NOW+7)
            fourth=claim()
            check("retry_same_notice",lambda:is_job(fourth,"dead_letter",2,"opened",2) and fourth["noticeId"]==third["noticeId"] and finish(fourth,"transient")=="pending")
            advance(NOW+10)
            def escalation_race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:return sorted(pool.map(lambda _:escalate(),range(2)))
            check("concurrent_escalation_once_at_deadline",lambda:escalation_race()==[0,1] and escalate()==0 and row("dead_letter",2,"escalated")["state"]=="pending")
            esc=claim()
            check("escalation_can_deliver_while_primary_retries",lambda:is_job(esc,"dead_letter",2,"escalated") and deliver(esc))
            check("escalation_confirmation_allows_ack",lambda:ack("dead_letter",2)=="acknowledged" and len(acks())==2)
            advance(NOW+11)
            last=claim()
            check("third_failure_terminal",lambda:is_job(last,"dead_letter",2,"opened",3) and finish(last,"transient")=="dead" and claim() is None)
            check("terminal_failure_not_false_confirmation",lambda:row("dead_letter",2,"opened")["confirmed_at"] is None and row("dead_letter",2,"opened")["received_at"] is None)
            advance(NOW+16)
            check("overdue_independent_incident",lambda:poll()["opened"]==1 and row("overdue_unresolved",1,"opened")["state"]=="pending")
            over=claim()
            check("other_incident_primary_delivered",lambda:is_job(over,"overdue_unresolved",1,"opened") and deliver(over))
            advance(NOW+25)
            check("other_escalation_not_early",lambda:escalate()==0)
            advance(NOW+26)
            check("other_escalation_at_deadline",lambda:escalate()==1 and escalate()==0)
            check("escalation_delivery_is_distinct",lambda:deliver(claim()) and len(history())==6)
            check("reporter_sanitized_history",lambda:all(set(x)=={"kind","generation","event","created_at","state","attempts","confirmed_at","received_at"} for x in history()) and all(set(x)=={"kind","generation","acknowledged_at"} for x in acks()))
            final=history();final_ack=acks()
            check("exact_final_states",lambda:{(x["kind"],x["generation"],x["event"],x["state"]) for x in final}=={("dead_letter",1,"opened","delivered"),("dead_letter",1,"resolved","delivered"),("dead_letter",2,"opened","dead"),("dead_letter",2,"escalated","delivered"),("overdue_unresolved",1,"opened","delivered"),("overdue_unresolved",1,"escalated","delivered")})
            check("exact_destination_receipt_count",lambda:psql("SELECT count(*) FROM rate_lab.notification_receipt;")=="5")
            advance(NOW+25)
            check("backward_clock_fails_closed",lambda:native("escalate")["http"]>=400 and native("claim")["http"]>=400 and history()==final)
            advance(NOW+26)
            check("native_history_exact_database",lambda:final==json.loads(psql("SELECT COALESCE(json_agg(x ORDER BY created_at,kind,generation,event),'[]') FROM rate_lab.notification_history x;")) and final_ack==json.loads(psql("SELECT COALESCE(json_agg(x ORDER BY acknowledged_at,kind,generation),'[]') FROM rate_lab.ack_history x;")))
            docker("stop",app)
            check("native_outage_no_ack_or_claim",lambda:native("claim")["http"]==0 and native("ack",{"fixtureOnly":True,"kind":"dead_letter","generation":2})["http"]==0)
            docker("start",app)
            check("native_restart_auth_ready",readiness)
            check("native_restart_preserves_history",lambda:history()==final and acks()==final_ack and claim() is None and escalate()==0)
            docker("stop",pg)
            check("database_outage_fails_closed",lambda:native("claim")["http"]!=200 and native("ack",{"fixtureOnly":True,"kind":"dead_letter","generation":2})["http"]!=200)
            docker("start",pg)
            for _ in range(30):
                if docker("exec",pg,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("database restart readiness timeout")
            def restored():
                for _ in range(5):
                    r=native("history")
                    if r["http"]==200:return r["result"]=={"notifications":final,"acknowledgements":final_ack} and claim() is None and escalate()==0
                    time.sleep(1)
                return False
            check("database_restart_preserves_notification_dedup",restored)
            report["notification_history"]=final;report["acknowledgements"]=final_ack
            stop.set();gateway.join(10)
            check("gateway_stopped_cleanly",lambda:gateway.exitcode==0)
            ready.close()
            stage="stop and unpublish disposable workflow"
            docker("rm","-f","-v",app)
            cli(state,"unpublish:workflow","--id="+WF_ID)
            cli(state,"export:workflow","--all","--output=/data/final.json")
            check("fixture_unpublished_after_rehearsal",lambda:all(not q["active"] for q in json.loads((state/"final.json").read_text())))
        report.update(status="passed",passed=len(checks),expected=EXPECTED,checks=checks,notification_count=6,fixture_receipts=5,terminal_failures=1,acknowledgements_count=2,external_notifications=0)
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
        report["limitations"]="Actual native n8n authenticated notification lifecycle routes. Fictional gateway records, simulated destination receipt and responder, synthetic clock. No live provider, scheduling or production acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
