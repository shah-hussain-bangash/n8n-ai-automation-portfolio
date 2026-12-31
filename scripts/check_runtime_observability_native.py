"""Private native n8n operational snapshot and incident lifecycle."""
import concurrent.futures as cf
import hashlib,json,multiprocessing as mp,os,re,secrets,subprocess,tempfile,time,sys,uuid
from pathlib import Path
from check_runtime_retry_queue_native import PG,N8N,BASELINE,ENV

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-observability-native"
from check_runtime_distributed_idempotency import worker as gateway_worker,request,raw as fixture_raw,NOW,OK
sys.path.insert(0,str(ROOT/"examples/runtime-transactional-outbox"))
from worker import FixtureWorker
PYTHON="python@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc"
WF_ID="NativeOpsMonitor01"
EXPECTED=44
def docker(*args,data=None,env=None,ok=True,timeout=180):
    r=subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def inspect(name):return json.loads(docker("inspect",name).stdout)[0]
def main():
    os.umask(0o077)
    name="native-outbox-"+secrets.token_hex(5);net=name+"-net";pg="distributed-rate-"+secrets.token_hex(6);app=name+"-app"
    key,adminpw,producerpw,workerpw=[secrets.token_hex(32) for _ in range(4)]
    headers={r:secrets.token_hex(32) for r in ("reporter","monitor")}
    gateway=None;stop=None;ready=None
    checks=[];stage="startup";started=time.monotonic()
    report={"scope":"native n8n operational metrics and incident lifecycle lab","n8n_image":N8N,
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
        roles={r:secrets.token_hex(32) for r in ("requester","approver","executor","auditor","monitor","reporter")}
        for role,pw in roles.items():psql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD \'"+pw+"\';")
        for folder in ("runtime-dead-letter-review","runtime-observability"):
            psql((ROOT/"examples"/folder/"schema.sql").read_text())
        check("reporter_cannot_poll",lambda:psql("SELECT NOT has_function_privilege('fixture_reporter','rate_lab.poll_incidents()','EXECUTE') AND NOT has_table_privilege('fixture_reporter','rate_lab.receipt','SELECT');")=="t")
        check("monitor_has_only_function_access",lambda:psql("SELECT has_function_privilege('fixture_monitor','rate_lab.poll_incidents()','EXECUTE') AND NOT has_table_privilege('fixture_monitor','rate_lab.alert_transition','INSERT');")=="t")
        raw=(DIR/"workflow.json").read_bytes();w=json.loads(raw)
        check("published_source_inactive",lambda:w["active"] is False and [n["type"] for n in w["nodes"]]==["n8n-nodes-base.webhook","n8n-nodes-base.code","n8n-nodes-base.postgres"]*2 and not w["pinData"])
        report["workflow_sha256"]=hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix="native-webhook-") as d:
            root=Path(d);state=root/"state";state.mkdir();creds=state/"creds.json";wf=state/"workflow.json";wf.write_bytes(raw)
            vals=[]
            for role in ("reporter","monitor"):
                vals.extend([{"id":"NativeOpsHeader"+role,"name":"Fixture "+role+" header","type":"httpHeaderAuth","data":{"name":"X-Fixture-Internal","value":headers[role]}},
                  {"id":"NativeOpsDB"+role,"name":"Fixture "+role+" database","type":"postgres","data":{"host":pg,"port":5432,"database":"postgres","user":"fixture_"+role,"password":roles[role],"ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":3}}])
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
            def alerts():return json.loads(psql("SELECT COALESCE(json_agg(x ORDER BY happened_at,kind,generation,event),'[]') FROM rate_lab.operational_alerts x;"))
            def native(role,payload=None,header=True,secret=None):
                r=docker("run","--rm","-i","--pull","never","--network",net,"--cap-drop","ALL","--security-opt","no-new-privileges",
                    "--mount",f"type=bind,source={ROOT},target=/lab,readonly",PYTHON,"python","-B","/lab/examples/runtime-observability-native/client.py",
                    data=json.dumps({"server":app,"secret":headers[role] if secret is None else secret,"role":role,"payload":{"fixtureOnly":True} if payload is None else payload,"header":header}).encode(),ok=False,timeout=40)
                if r.returncode:raise RuntimeError("private client failed")
                return json.loads(r.stdout)
            def result(role):
                r=native(role)
                if r["http"]!=200 or not isinstance(r["result"],dict):raise RuntimeError("native reporting failed")
                return r["result"]
            def metrics():return result("reporter")
            def poll():return result("monitor")
            def m(**expect):
                x=metrics()["scopes"]["all"]
                return all(x[k]==v for k,v in expect.items())
            def transition(o,r):
                x=poll()
                return x["opened"]==o and x["resolved"]==r and x["externalDispatch"] is False
            def readiness():
                for _ in range(30):
                    r=native("reporter",header=False)
                    if r["http"] in (401,403):return True
                    time.sleep(1)
                return False
            check("native_header_auth_ready",readiness)
            check("monitor_requires_authentication",lambda:native("monitor",header=False)["http"] in (401,403))
            check("reporter_header_cannot_poll",lambda:native("monitor",secret=headers["reporter"])["http"] in (401,403))
            check("monitor_header_cannot_report",lambda:native("reporter",secret=headers["monitor"])["http"] in (401,403))
            check("malformed_request_fails_without_incident",lambda:native("monitor",{"fixtureOnly":True,"query":"SELECT 1"})["http"]>=400 and alerts()==[])
            check("empty_snapshot_unknown",lambda:m(accepted=0,slaEligible=0,slaBasisPoints=None))
            check("empty_poll_no_alerts",lambda:transition(0,0) and alerts()==[])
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
            check("accepted_pending_not_eligible",lambda:req("fast")==OK and m(accepted=1,pending=1,slaEligible=0))
            job=w1.claim();advance(NOW+3)
            check("on_time_confirmation",lambda:w1.apply(job)=="applied" and w1.finish(job,"success")=="delivered" and m(delivered=1,slaEligible=1,slaOnTime=1,slaBasisPoints=10000))
            check("second_receipt_pending",lambda:req("slow","seo")==OK and m(accepted=2,pending=1))
            advance(NOW+13)
            check("deadline_inclusive",lambda:m(overdueUnresolved=0,slaEligible=1) and transition(0,0))
            advance(NOW+14)
            check("overdue_report_does_not_poll",lambda:m(overdueUnresolved=1,slaEligible=2,slaBreaches=1,slaBasisPoints=5000) and alerts()==[])
            def race():
                with cf.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:poll(),range(2)))
                return sorted(x["opened"] for x in r)==[0,1] and len(alerts())==1
            check("concurrent_native_poll_deduplicates",race)
            check("repeat_poll_no_duplicate",lambda:transition(0,0) and len(alerts())==1)
            j=w1.claim();advance(NOW+19)
            check("stale_lease_incident",lambda:m(staleLeases=1) and transition(1,0))
            j=w2.claim()
            check("reclaim_resolves_stale_lease",lambda:j["eventId"]=="slow" and transition(0,1))
            check("dead_letter_incident",lambda:w2.finish(j,"permanent")=="dead" and transition(1,0))
            rid=scalar("requester","SELECT rate_lab.request_review('seo','slow','replay','dependency_recovered');")
            check("pending_review_report",lambda:metrics()["pendingReviews"]==1)
            check("approved_replay_resolves_dead",lambda:scalar("approver","SELECT rate_lab.decide_review('"+rid+"','approved');")=="approved" and scalar("executor","SELECT rate_lab.execute_review('"+rid+"');")=="replayed" and transition(0,1))
            advance(NOW+20);j=w1.claim()
            check("late_delivery_resolves_overdue",lambda:w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered" and transition(0,1) and m(delivered=2,slaBreaches=1))
            check("dead_letter_generation_reopens",lambda:req("expired","support")==OK and w2.finish(w2.claim(),"permanent")=="dead" and transition(1,0))
            r2=scalar("requester","SELECT rate_lab.request_review('support','expired','replay','dependency_recovered');")
            advance(NOW+30)
            check("expired_review_incident",lambda:metrics()["expiredReviews"]==1 and transition(1,0))
            check("expired_review_deduplicates",lambda:transition(0,0))
            check("expired_review_resolves",lambda:scalar("approver","SELECT rate_lab.decide_review('"+r2+"','approved');")=="expired" and transition(0,1))
            check("fourth_receipt_fresh",lambda:req("boundary","crm")==OK and m(accepted=4,slaEligible=2))
            advance(NOW+31)
            check("overdue_generation_reopens",lambda:transition(1,0) and m(overdueUnresolved=1))
            advance(NOW+40);j=w1.claim()
            check("exact_boundary_confirmation",lambda:w1.apply(j)=="applied" and w1.finish(j,"success")=="delivered" and m(accepted=4,delivered=3,dead=1,slaEligible=4,slaOnTime=2,slaBreaches=2,slaBasisPoints=5000))
            final=metrics();before=alerts()
            check("native_snapshot_exact_database_metrics",lambda:final==json.loads(psql("SELECT rate_lab.ops_snapshot();")))
            check("aggregate_only_response",lambda:set(final)=={"asOf","slaSeconds","scopes","expiredReviews","pendingReviews"} and set(final["scopes"])=={"all","crm","seo","support"} and all(set(v)=={"accepted","pending","leased","dead","delivered","overdueUnresolved","staleLeases","slaEligible","slaOnTime","slaBreaches","slaBasisPoints"} for v in final["scopes"].values()))
            want={("overdue_unresolved",1,"opened"),("overdue_unresolved",1,"resolved"),("overdue_unresolved",2,"opened"),("stale_lease",1,"opened"),("stale_lease",1,"resolved"),("dead_letter",1,"opened"),("dead_letter",1,"resolved"),("dead_letter",2,"opened"),("expired_review",1,"opened"),("expired_review",1,"resolved")}
            check("exact_ten_persistent_transitions",lambda:len(before)==10 and {(x["kind"],x["generation"],x["event"]) for x in before}==want)
            advance(NOW+39)
            check("backward_clock_no_healthy_report",lambda:native("reporter")["http"]>=400 and native("monitor")["http"]>=400 and alerts()==before)
            advance(NOW+40)
            docker("stop",app)
            check("native_outage_no_healthy_report",lambda:native("reporter")["http"]==0 and alerts()==before)
            docker("start",app)
            check("native_restart_recovers_auth",readiness)
            check("native_restart_preserves_incident_dedup",lambda:metrics()==final and transition(0,0) and alerts()==before)
            docker("stop",pg)
            check("database_outage_fails_closed",lambda:native("reporter")["http"]!=200 and native("monitor")["http"]!=200)
            docker("start",pg)
            for _ in range(30):
                if docker("exec",pg,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("database restart readiness timeout")
            def restored():
                for _ in range(5):
                    r=native("reporter")
                    if r["http"]==200:return r["result"]==final and transition(0,0) and alerts()==before
                    time.sleep(1)
                return False
            check("database_restart_metrics_and_alerts_persist",restored)
            report["metrics"]=final;report["alert_transitions"]=before
            stop.set();gateway.join(10)
            check("gateway_stopped_cleanly",lambda:gateway.exitcode==0)
            ready.close()
            stage="stop and unpublish disposable workflow"
            docker("rm","-f","-v",app)
            cli(state,"unpublish:workflow","--id="+WF_ID)
            cli(state,"export:workflow","--all","--output=/data/final.json")
            check("fixture_unpublished_after_rehearsal",lambda:all(not q["active"] for q in json.loads((state/"final.json").read_text())))
        report.update(status="passed",passed=len(checks),expected=EXPECTED,checks=checks,alert_transition_count=10,open_incidents=2,external_notifications=0)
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
        report["limitations"]="Actual authenticated native monitoring routes with synthetic receipt and destination fixtures, simulated clock and actual container restart. No scheduled polling, external notifications, live SLA or production acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
