"""Private fixed-interval scheduler, capacity and fenced-run fixture."""
import concurrent.futures as cf,json,os,secrets,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
NOW=1798632000
EXPECTED=43
def docker(*args,data=None,env=None,timeout=30):
    return subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=timeout)
def main():
    os.umask(0o077);name="scheduler-"+secrets.token_hex(6);admin=secrets.token_hex(32)
    roles={r:secrets.token_hex(32) for r in ("scheduler","runner","effect","schedule_report")}
    checks=[];stage="startup";report={"scope":"distributed durable scheduling and fenced execution fixture","postgres_image":PG,"production_changes":False,"external_effects":0}
    def check(label,fn):
        nonlocal stage
        stage=label;assert fn();checks.append(label)
    def admin_sql(q):
        r=docker("exec","-i",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=q.encode())
        if r.returncode:raise RuntimeError("fixture SQL failed")
        return r.stdout.decode().strip()
    def query(role,q):
        return docker("exec","-i","-e","PGPASSWORD","-e","PGOPTIONS",name,"psql","-X","-qAt","-w","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-U","fixture_"+role,"-d","postgres",data=q.encode(),env={**os.environ,"PGPASSWORD":roles[role],"PGOPTIONS":"-c statement_timeout=2500"})
    def scalar(role,q):
        r=query(role,q)
        if r.returncode:raise RuntimeError("fixture role query failed")
        return r.stdout.decode().strip()
    def advance(t):admin_sql("UPDATE schedule_lab.clock SET fixture_now="+str(NOW+t)+" WHERE id=1;")
    def tick():return json.loads(scalar("scheduler","SELECT schedule_lab.tick();"))
    def claim():
        v=scalar("runner","SELECT schedule_lab.claim();")
        return json.loads(v) if v else None
    def apply(j):return scalar("effect","SELECT schedule_lab.apply('"+j["leaseToken"]+"');")
    def finish(j,outcome="success"):return scalar("runner","SELECT schedule_lab.complete('"+j["leaseToken"]+"','"+outcome+"');")
    def history(view,order):return json.loads(scalar("schedule_report","SELECT COALESCE(json_agg(x ORDER BY "+order+"),'[]') FROM schedule_lab."+view+" x;"))
    def rows():return history("run_history","schedule,due_at")
    def gaps():return history("skipped_history","schedule,first_due")
    def cursors():return history("cursor_history","name")
    def is_job(j,s,d,a=1):return (j["schedule"],j["dueAt"],j["attempt"])==(s,NOW+d,a)
    def complete(j):return apply(j)=="applied" and finish(j)=="completed"
    def counts(e,s):
        x=tick();return (x["enqueued"],x["skipped"],x["externalDispatch"])==(e,s,False)
    def race(fn,n=2):
        with cf.ThreadPoolExecutor(max_workers=n) as pool:return list(pool.map(lambda _:fn(),range(n)))
    try:
        r=docker("run","-d","--pull","never","--network","none","--name",name,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD","-e","POSTGRES_INITDB_ARGS",PG,env={**os.environ,"POSTGRES_PASSWORD":admin,"POSTGRES_INITDB_ARGS":"--auth-host=scram-sha-256"})
        if r.returncode:raise RuntimeError("container startup failed")
        for _ in range(60):
            if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        for role,pw in roles.items():admin_sql("CREATE ROLE fixture_"+role+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '"+pw+"';")
        admin_sql((ROOT/"examples/runtime-scheduler/schema.sql").read_text())
        check("network_disabled",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none")
        check("role_separation",lambda:query("runner","SELECT schedule_lab.tick();").returncode!=0 and query("scheduler","SELECT schedule_lab.claim();").returncode!=0 and query("runner","SELECT schedule_lab.apply(NULL);").returncode!=0 and query("effect","SELECT schedule_lab.complete(NULL,'success');").returncode!=0)
        check("no_raw_table_access",lambda:all(query(r,"SELECT * FROM schedule_lab.run;").returncode!=0 and query(r,"UPDATE schedule_lab.clock SET fixture_now=0;").returncode!=0 for r in roles))
        check("empty_history",lambda:rows()==[] and gaps()==[] and claim() is None)
        admin_sql("CREATE FUNCTION schedule_lab.fail_run() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.schedule='seo' THEN RAISE EXCEPTION 'fixture enqueue failure'; END IF; RETURN NEW; END $$; CREATE TRIGGER fail_run BEFORE INSERT ON schedule_lab.run FOR EACH ROW EXECUTE FUNCTION schedule_lab.fail_run();")
        check("tick_rollback_across_schedules",lambda:query("scheduler","SELECT schedule_lab.tick();").returncode!=0 and rows()==[] and all(x["next_due"]==NOW for x in cursors()))
        admin_sql("DROP TRIGGER fail_run ON schedule_lab.run; DROP FUNCTION schedule_lab.fail_run();")
        check("concurrent_ticks_once",lambda:sorted(x["enqueued"] for x in race(tick))==[0,2] and len(rows())==2)
        check("repeat_tick_idempotent",lambda:counts(0,0))
        jobs=race(claim)
        check("different_schedules_parallel_claim",lambda:{(x["schedule"],x["dueAt"]) for x in jobs}=={("crm",NOW),("seo",NOW)} and claim() is None)
        crm=next(x for x in jobs if x["schedule"]=="crm");seo=next(x for x in jobs if x["schedule"]=="seo")
        check("success_without_evidence_rejected",lambda:finish(crm)=="unconfirmed")
        check("effect_applied_exactly_once",lambda:apply(crm)=="applied" and apply(crm)=="duplicate")
        advance(4)
        check("no_early_reclaim",lambda:claim() is None)
        check("seo_completes_separately",lambda:complete(seo))
        advance(5)
        check("expired_lease_fenced",lambda:apply(crm)=="stale" and finish(crm)=="stale")
        reclaimed=claim()
        check("reclaim_preserves_run_key",lambda:is_job(reclaimed,"crm",0,2) and reclaimed["leaseToken"]!=crm["leaseToken"])
        check("discarded_ack_recovers_no_duplicate_effect",lambda:apply(reclaimed)=="duplicate" and finish(reclaimed)=="completed")
        advance(9)
        check("no_early_slot",lambda:counts(0,0))
        advance(10)
        check("exact_due_boundary",lambda:counts(1,0))
        j=claim()
        check("transient_retry",lambda:is_job(j,"crm",10) and finish(j,"transient")=="pending" and claim() is None)
        advance(11)
        check("retry_not_early",lambda:claim() is None)
        advance(12)
        j2=claim()
        check("retry_new_token",lambda:is_job(j2,"crm",10,2) and j2["leaseToken"]!=j["leaseToken"] and finish(j2,"transient")=="pending")
        advance(16)
        j3=claim()
        check("third_attempt_terminal",lambda:is_job(j3,"crm",10,3) and finish(j3,"transient")=="dead" and claim() is None)
        advance(60)
        check("bounded_missed_job_recovery",lambda:counts(6,2) and len(rows())==9)
        check("exact_skipped_range",lambda:gaps()==[{"schedule":"crm","first_due":NOW+20,"last_due":NOW+30,"slot_count":2,"recorded_at":NOW+60}])
        check("cursor_advances_to_next_slot",lambda:cursors()==[{"name":"crm","period_seconds":10,"next_due":NOW+70},{"name":"seo","period_seconds":20,"next_due":NOW+80}])
        check("repeat_catchup_does_not_duplicate",lambda:counts(0,0))
        jobs=race(claim)
        check("oldest_per_schedule_and_parallel",lambda:{(x["schedule"],x["dueAt"]) for x in jobs}=={("crm",NOW+40),("seo",NOW+20)} and claim() is None)
        crm=next(x for x in jobs if x["schedule"]=="crm");seo=next(x for x in jobs if x["schedule"]=="seo")
        check("one_schedule_can_progress_while_other_leased",lambda:complete(seo))
        seo2=claim()
        check("next_seo_run_without_crm_overlap",lambda:is_job(seo2,"seo",40) and claim() is None)
        check("seo_second_completion",lambda:complete(seo2))
        seo3=claim()
        check("seo_third_completion",lambda:is_job(seo3,"seo",60) and complete(seo3) and claim() is None)
        advance(65)
        crm2=claim()
        check("expired_crm_reclaim_before_later_slots",lambda:is_job(crm2,"crm",40,2) and finish(crm)=="stale" and complete(crm2))
        crm3=claim()
        check("oldest_remaining_crm",lambda:is_job(crm3,"crm",50) and finish(crm3,"permanent")=="dead")
        crm4=claim()
        check("next_crm_after_terminal",lambda:is_job(crm4,"crm",60) and complete(crm4))
        advance(100)
        check("second_catchup_bounded",lambda:counts(5,1))
        check("outstanding_capacity_bound",lambda:all(v<=3 for v in json.loads(admin_sql("SELECT json_agg(n) FROM (SELECT count(*) n FROM schedule_lab.run WHERE state IN ('pending','leased') GROUP BY schedule) x;"))))
        advance(110)
        check("full_capacity_explicit_skip",lambda:counts(0,1))
        check("gap_records_exact_slot_counts",lambda:sum(x["slot_count"] for x in gaps())==4)
        check("reporter_history_no_tokens",lambda:all(set(x)=={"schedule","due_at","state","attempts","completed_at","applied_at"} for x in rows()))
        final=rows();final_gaps=gaps();final_cursors=cursors()
        check("no_duplicate_effects_or_false_completion",lambda:admin_sql("SELECT count(*) FROM schedule_lab.effect;")=="7" and all(x["applied_at"] is not None for x in final if x["state"]=="completed") and all(x["completed_at"] is None for x in final if x["state"]!="completed"))
        check("all_due_slots_accounted_for",lambda:len(final)+sum(x["slot_count"] for x in final_gaps)==18)
        advance(109)
        check("backward_clock_fails_closed",lambda:query("scheduler","SELECT schedule_lab.tick();").returncode!=0 and query("runner","SELECT schedule_lab.claim();").returncode!=0 and rows()==final)
        advance(110)
        assert docker("stop",name).returncode==0
        check("database_outage_fails_closed",lambda:query("scheduler","SELECT schedule_lab.tick();").returncode!=0 and query("runner","SELECT schedule_lab.claim();").returncode!=0)
        assert docker("start",name).returncode==0
        for _ in range(30):
            if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres").returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database restart readiness timeout")
        check("restart_preserves_pending_and_cursors",lambda:rows()==final and gaps()==final_gaps and cursors()==final_cursors and counts(0,0))
        report.update(status="passed",passed=len(checks),expected=EXPECTED,checks=checks,run_history=final,skipped_history=final_gaps,cursors=final_cursors,run_count=len(final),skipped_slots=sum(x["slot_count"] for x in final_gaps),effect_count=7)
        assert len(checks)==EXPECTED
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=EXPECTED,checks=checks)
    finally:
        cleanup=True
        if docker("inspect",name).returncode==0:cleanup=docker("rm","-f","-v",name).returncode==0
        report["cleanup_success"]=cleanup;print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
