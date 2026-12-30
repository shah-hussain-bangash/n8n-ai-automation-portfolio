"""Isolated operational-state backup and recovery; never connect to a live database."""
import hashlib,json,os,secrets,subprocess,time
from datetime import datetime,timezone,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
ROLES=("retry_submit","retryworkera","retryworkerb","retry_reaper","retry_recover","audit_ingest","audit_worker")
OWNERS=("retry_owner","audit_owner")
TABLES={"retry_lab":("job","attempt_log","dead_letter"),"audit_lab":("audit_checkpoint","audit_batch","audit_event","alert_outbox","fixture_receiver","escalation_queue")}
def run(args,data=None,env=None,ok=True):
    r=subprocess.run(args,input=data,capture_output=True,env=env,timeout=180)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed: "+args[1])
    return r
def docker(*a,**kw):return run(["docker",*a],**kw)
def q(v):return "NULL" if v is None else str(v) if isinstance(v,int) else "'"+str(v).replace("'","''")+"'"
def call(fn,*args):return "SELECT "+fn+"("+",".join(q(v) for v in args)+");"
def at(s):return (datetime(2026,12,30,10,20,tzinfo=timezone.utc)+timedelta(seconds=s)).isoformat()
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    label="continuity-"+secrets.token_hex(5);src=label+"-src";dst=label+"-dst"
    checks=[];stage="startup";start=time.monotonic();secrets_by_server={}
    report={"scope":"isolated PostgreSQL operational state backup and continuity rehearsal","postgres_image":PG,"production_changes":False,"external_effects":0}
    def check(name,f):
        nonlocal stage
        stage=name
        assert f()
        checks.append(name)
    def eq(name,a,b):check(name,lambda:a==b)
    def db(server,sql,ok=True,role=None):
        args=["exec","-i"]
        env=None
        if role:
            args+=["-e","PGPASSWORD"]
            env={**os.environ,"PGPASSWORD":secrets_by_server[server][role]}
        args += [server,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U",role or "postgres","-d","postgres"]
        if role:args += ["-h","127.0.0.1"]
        r=docker(*args,data=("SET TIME ZONE 'UTC';\n"+sql).encode(),env=env,ok=False)
        if ok and r.returncode:
            err=r.stderr.decode(errors="replace")
            for pws in secrets_by_server.values():
                for pw in pws.values():err=err.replace(pw,"[redacted]")
            report["sql_error"]=next((s[:200] for s in err.splitlines() if "ERROR:" in s),"unknown")
            raise RuntimeError("database statement failed")
        return r.stdout.decode().strip() if ok else r
    def deny(server,role,sql,reason="permission denied"):
        r=db(server,sql,ok=False,role=role);return r.returncode!=0 and reason in r.stderr.decode()
    def ready(server):
        for _ in range(50):
            if docker("exec",server,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:return
            time.sleep(1)
        raise RuntimeError("readiness timeout")
    def start_pg(server):
        docker("run","-d","--name",server,"--network","none","--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        ready(server)
        pw={r:secrets.token_hex(32) for r in ROLES};secrets_by_server[server]=pw
        db(server,"".join("CREATE ROLE "+r+" NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;" for r in OWNERS)+
           "".join("CREATE ROLE "+r+" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD '"+p+"';" for r,p in pw.items())+
           "REVOKE TEMP ON DATABASE postgres FROM PUBLIC; REVOKE CREATE ON SCHEMA public FROM PUBLIC;")
    def snapshot(server):
        out={}
        for schema,tables in TABLES.items():
            for tab in tables:
                out[schema+"."+tab]=json.loads(db(server,"SELECT coalesce(jsonb_agg(to_jsonb(v) ORDER BY to_jsonb(v)::text),'[]'::jsonb) FROM "+schema+"."+tab+" v;"))
        return out
    def acl(server):
        # Compare actual ownership and all ACL entries, not merely expected grants.
        result={}
        for name,sql in {
         "schemas":"SELECT n.nspname,r.rolname,coalesce(ARRAY(SELECT x::text FROM unnest(coalesce(n.nspacl,acldefault('n',n.nspowner))) x ORDER BY x::text)::text,'') FROM pg_namespace n JOIN pg_roles r ON r.oid=n.nspowner WHERE n.nspname IN ('retry_lab','audit_lab') ORDER BY 1;",
         "tables":"SELECT n.nspname,c.relname,r.rolname,coalesce(ARRAY(SELECT x::text FROM unnest(coalesce(c.relacl,acldefault('r',c.relowner))) x ORDER BY x::text)::text,'') FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_roles r ON r.oid=c.relowner WHERE n.nspname IN ('retry_lab','audit_lab') AND c.relkind='r' ORDER BY 1,2;",
         "functions":"SELECT n.nspname,p.proname,pg_get_function_identity_arguments(p.oid),r.rolname,p.prosecdef,coalesce(p.proconfig::text,''),coalesce(ARRAY(SELECT x::text FROM unnest(coalesce(p.proacl,acldefault('f',p.proowner))) x ORDER BY x::text)::text,''),pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_roles r ON r.oid=p.proowner WHERE n.nspname IN ('retry_lab','audit_lab') ORDER BY 1,2,3;"
        }.items():result[name]=db(server,sql)
        return result
    def invoke(server,fn,*args,role=None):return db(server,call(fn,*args),role=role)
    def queue_enq(job,mode,s,server=src):return invoke(server,"retry_lab.api_enqueue",job,mode,at(s),role="retry_submit")
    def queue_claim(lease,s,server=src,role="retryworkera"):return json.loads(invoke(server,"retry_lab.api_claim",lease,at(s),role=role))
    def queue_finish(job,lease,s,kind,error=None,outcome=None,server=src,role="retryworkera"):
        return invoke(server,"retry_lab.api_finish",job,lease,at(s),kind,error,outcome,0,role=role)
    def verify_manifest(archive,manifest):
        return isinstance(manifest,dict) and manifest.get("format")=="pg_custom" and manifest.get("schemas")==["audit_lab","retry_lab"] and manifest.get("bytes")==len(archive) and manifest.get("sha256")==sha(archive)
    def restore(server,archive,manifest):
        if not verify_manifest(archive,manifest):raise ValueError("integrity gate rejected archive")
        docker("exec","-i",server,"pg_restore","-U","postgres","-d","postgres","--exit-on-error","--single-transaction",data=archive)
    def reject_manifest(archive,manifest):
        try:restore(dst,archive,manifest)
        except ValueError:return True
        return False
    try:
        start_pg(src);start_pg(dst)
        report["postgres_version"]=db(src,"SHOW server_version;")
        check("independent_isolated_instances",lambda:all(json.loads(docker("inspect",s).stdout)[0]["HostConfig"]["NetworkMode"]=="none" and not json.loads(docker("inspect",s).stdout)[0]["HostConfig"]["PortBindings"] for s in (src,dst)))
        check("independently_provisioned_role_passwords",lambda:all(secrets_by_server[src][r]!=secrets_by_server[dst][r] for r in ROLES))
        stage="install exact schemas"
        retry=(ROOT/"examples/runtime-retry-queue-postgres/schema.sql").read_bytes();audit=(ROOT/"examples/runtime-audit-outbox/schema.sql").read_bytes()
        report["retry_schema_sha256"]=sha(retry);report["audit_schema_sha256"]=sha(audit)
        db(src,"GRANT CREATE ON DATABASE postgres TO retry_owner; SET ROLE retry_owner;\n"+retry.decode())
        db(src,"REVOKE CREATE ON DATABASE postgres FROM retry_owner;"+(ROOT/"examples/runtime-retry-queue-native/permissions.sql").read_text())
        db(src,"CREATE SCHEMA audit_lab AUTHORIZATION audit_owner; SET ROLE audit_owner; SET search_path TO audit_lab,pg_catalog;\n"+audit.decode())
        db(src,(ROOT/"examples/runtime-audit-outbox-native/permissions.sql").read_text())
        stage="seed queue"
        queue_enq("job-done","read_only",0);queue_claim("lease-done",0);queue_finish("job-done","lease-done",1,"success")
        queue_enq("job-dead","read_only",3);queue_claim("lease-dead",3);queue_finish("job-dead","lease-dead",4,"failure","permanent","not_applied")
        queue_enq("job-uncertain","non_idempotent",6);queue_claim("lease-uncertain",6)
        queue_enq("job-retry","idempotent_write",9);queue_claim("lease-retry",9);queue_finish("job-retry","lease-retry",10,"failure","timeout","not_applied")
        queue_enq("job-pending","read_only",12)
        eq("source_queue_has_all_five_states",db(src,"SELECT string_agg(state,',' ORDER BY state) FROM retry_lab.job;"),"dead_letter,leased,pending,retry_wait,succeeded")
        stage="seed audit with exact reducer"
        js='const fs=require("fs");const w=JSON.parse(fs.readFileSync(process.argv[1]));const p=JSON.parse(fs.readFileSync(process.argv[2]));const source=new Function(p.nodes[1].parameters.jsCode)()[0].json;const f=new Function("$input",w.nodes[2].parameters.jsCode);console.log(JSON.stringify(f({first:()=>({json:source})})[0].json));'
        payload=json.loads(run(["node","-e",js,str(ROOT/"examples/runtime-incident-monitoring/workflow.json"),str(ROOT/"examples/runtime-audit-outbox-native/ingest.json")]).stdout)
        eq("audit_batch_committed",invoke(src,"audit_lab.apply_batch","batch-1",0,json.dumps(payload),role="audit_ingest"),"committed")
        alert=json.loads(invoke(src,"audit_lab.claim_alert","fixture-worker-1",at(120),role="audit_worker"))
        receipt=invoke(src,"audit_lab.fixture_send",alert["alertId"],alert["worker"],alert["attempt"],at(120),role="audit_worker")
        eq("lost_ack_receipt_present",db(src,"SELECT count(*) FROM audit_lab.fixture_receiver;"),"1")
        eq("lost_ack_alert_still_leased",db(src,"SELECT state FROM audit_lab.alert_outbox;"),"leased")
        # No concurrent writers in fixture; the archive represents one PostgreSQL snapshot across both schemas.
        before=snapshot(src);before_acl=acl(src)
        stage="backup capture";backup_started=time.monotonic()
        archive=docker("exec",src,"pg_dump","-U","postgres","-d","postgres","--format=custom","--schema=audit_lab","--schema=retry_lab").stdout
        report["backup_capture_seconds"]=round(time.monotonic()-backup_started,3)
        manifest={"format":"pg_custom","schemas":["audit_lab","retry_lab"],"bytes":len(archive),"sha256":sha(archive)}
        check("custom_archive_and_integrity_manifest",lambda:archive.startswith(b"PGDMP") and len(archive)>1000 and verify_manifest(archive,manifest))
        report["archive_size_bytes"]=len(archive);report["archive_sha256"]=manifest["sha256"]
        check("archive_listing_readable",lambda:docker("exec","-i",src,"pg_restore","--list",data=archive,ok=False).returncode==0)
        check("truncated_manifest_rejected",lambda:reject_manifest(archive[:len(archive)//2],manifest))
        corrupted=bytearray(archive);corrupted[len(corrupted)//2]^=1
        check("modified_archive_rejected",lambda:reject_manifest(bytes(corrupted),manifest))
        check("wrong_manifest_rejected",lambda:reject_manifest(archive,{**manifest,"sha256":"0"*64}))
        check("missing_scope_manifest_rejected",lambda:reject_manifest(archive,{**manifest,"schemas":["retry_lab"]}))
        eq("rejected_archives_leave_target_empty",db(dst,"SELECT count(*) FROM pg_namespace WHERE nspname IN ('audit_lab','retry_lab');"),"0")
        stage="truncated transaction restore"
        truncated=docker("exec","-i",dst,"pg_restore","-U","postgres","-d","postgres","--exit-on-error","--single-transaction",data=archive[:len(archive)//2],ok=False)
        check("truncated_native_restore_failed",lambda:truncated.returncode!=0)
        eq("failed_native_restore_atomic",db(dst,"SELECT count(*) FROM pg_namespace WHERE nspname IN ('audit_lab','retry_lab');"),"0")
        eq("source_post_backup_write",queue_enq("job-after-backup","read_only",200),"enqueued")
        report["synthetic_post_backup_events"]=1
        stage="clean target restoration";restore_start=time.monotonic();restore(dst,archive,manifest)
        report["restore_command_seconds"]=round(time.monotonic()-restore_start,3)
        eq("all_nine_table_contents_exact",snapshot(dst),before)
        actual_acl=acl(dst)
        if actual_acl!=before_acl:report["acl_mismatch_categories"]=[k for k in before_acl if before_acl[k]!=actual_acl[k]]
        eq("all_schema_table_function_acls_owners_and_definitions",actual_acl,before_acl)
        eq("target_excludes_post_backup_job",db(dst,"SELECT count(*) FROM retry_lab.job WHERE job_id='job-after-backup';"),"0")
        eq("source_retains_post_backup_job",db(src,"SELECT count(*) FROM retry_lab.job WHERE job_id='job-after-backup';"),"1")
        check("restored_worker_denied_raw_queue_tables",lambda:deny(dst,"retryworkera","SELECT * FROM retry_lab.job;"))
        check("restored_worker_denied_recovery",lambda:deny(dst,"retryworkera",call("retry_lab.api_recover","job-dead","approval-x","confirmed_applied",at(201))))
        check("restored_submitter_denied_claim",lambda:deny(dst,"retry_submit",call("retry_lab.api_claim","lease-x",at(201))))
        check("restored_audit_worker_denied_raw_receipts",lambda:deny(dst,"audit_worker","DELETE FROM audit_lab.fixture_receiver;"))
        check("restored_worker_b_cannot_settle_a",lambda:deny(dst,"retryworkerb",call("retry_lab.api_finish","job-uncertain","lease-uncertain",at(7),"success",None,None,0),"stale_lease"))
        eq("old_lease_remains_held_on_restore",db(dst,"SELECT state FROM retry_lab.job WHERE job_id='job-uncertain';"),"leased")
        # The synthetic operator explicitly authorizes isolated reconciliation; nothing is auto-resumed.
        eq("expired_uncertain_job_requires_review",invoke(dst,"retry_lab.api_expire","job-uncertain","lease-uncertain","retryworkera",at(126),role="retry_reaper"),"review_required")
        check("unsafe_recovery_rejected",lambda:deny(dst,"retry_recover",call("retry_lab.api_recover","job-uncertain","approval-u","safe_idempotent",at(127)),"unsafe_recovery"))
        eq("confirmed_applied_reconciles_without_resend",invoke(dst,"retry_lab.api_recover","job-uncertain","approval-u","confirmed_applied",at(127),role="retry_recover"),"succeeded")
        eq("uncertain_attempt_count_unchanged",db(dst,"SELECT count(*) FROM retry_lab.attempt_log WHERE job_id='job-uncertain';"),"1")
        eq("restored_dead_letter_recovery",invoke(dst,"retry_lab.api_recover","job-dead","approval-d","confirmed_not_applied",at(128),role="retry_recover"),"pending")
        pending=queue_claim("lease-pending",128,dst,"retryworkerb")
        check("restored_pending_claim_preserves_identity",lambda:pending["jobId"]=="job-pending" and pending["idempotencyKey"]=="job-pending" and pending["worker"]=="retryworkerb")
        eq("restored_pending_settlement",queue_finish("job-pending","lease-pending",129,"success",server=dst,role="retryworkerb"),"succeeded")
        retryjob=queue_claim("lease-retry-new",130,dst,"retryworkerb")
        check("restored_due_retry_preserves_attempt",lambda:retryjob["jobId"]=="job-retry" and retryjob["attempt"]==2 and retryjob["idempotencyKey"]=="job-retry")
        eq("restored_retry_settlement",queue_finish("job-retry","lease-retry-new",131,"success",server=dst,role="retryworkerb"),"succeeded")
        recovered=queue_claim("lease-recovered",132,dst,"retryworkerb")
        check("restored_approved_generation",lambda:recovered["jobId"]=="job-dead" and recovered["generation"]==1 and recovered["attempt"]==1)
        eq("restored_recovered_settlement",queue_finish("job-dead","lease-recovered",133,"success",server=dst,role="retryworkerb"),"succeeded")
        new_alert=json.loads(invoke(dst,"audit_lab.claim_alert","fixture-worker-2",at(181),role="audit_worker"))
        check("restored_alert_reclaim",lambda:new_alert["alertId"]==alert["alertId"] and new_alert["attempt"]==2)
        new_receipt=invoke(dst,"audit_lab.fixture_send",new_alert["alertId"],new_alert["worker"],new_alert["attempt"],at(181),role="audit_worker")
        eq("restored_simulated_receipt_deduplicates",new_receipt,receipt)
        eq("restored_alert_acknowledged",invoke(dst,"audit_lab.complete_alert",new_alert["alertId"],new_alert["worker"],new_alert["attempt"],at(182),"sent",new_receipt,role="audit_worker"),"sent")
        eq("target_single_receipt",db(dst,"SELECT count(*) FROM audit_lab.fixture_receiver;"),"1")
        eq("target_all_five_jobs_succeeded",db(dst,"SELECT count(*) FROM retry_lab.job WHERE state='succeeded';"),"5")
        eq("target_all_attempts_settled",db(dst,"SELECT count(*)||','||count(finished_at) FROM retry_lab.attempt_log;"),"7,7")
        eq("target_two_dead_letters_reconciled",db(dst,"SELECT count(*)||','||count(approval_id) FROM retry_lab.dead_letter;"),"2,2")
        eq("source_alert_still_leased",db(src,"SELECT state FROM audit_lab.alert_outbox;"),"leased")
        eq("source_uncertain_job_still_leased",db(src,"SELECT state FROM retry_lab.job WHERE job_id='job-uncertain';"),"leased")
        report["restore_and_reconcile_seconds"]=round(time.monotonic()-restore_start,3)
        assert len(checks)==46
        report.update(status="passed",passed=len(checks),expected=46,checks=checks)
    except Exception as e:report.update(status="failed",passed=len(checks),expected=46,checks=checks,failed_stage=stage,failure_type=type(e).__name__)
    finally:
        cleanup=[docker("rm","-f","-v",s,ok=False).returncode==0 for s in (src,dst)]
        report["cleanup_success"]=all(cleanup);report["elapsed_seconds"]=round(time.monotonic()-start,3)
        report["limitations"]="One logical snapshot, self-generated digest manifest (not signed), lab-only clocks and approvals, simulated receipt sink; no encrypted/off-site backup, WAL/PITR, real provider reconciliation, n8n runtime restore, production RTO/RPO or security acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
