"""Disposable PostgreSQL rotation lab; never rotates production credentials."""
import json,os,secrets,subprocess,time
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
def run(args,data=None,env=None,ok=True):
    r=subprocess.run(args,input=data,capture_output=True,env=env,timeout=180)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed")
    return r
def docker(*a,**kw):return run(["docker",*a],**kw)
def main():
    name="rotation-fixture-"+secrets.token_hex(5);checks=[];stage="startup";start=time.monotonic();held=[]
    old,new,other,rolled=[secrets.token_hex(32) for _ in range(4)]
    report={"scope":"isolated PostgreSQL client password rotation and session revocation lab","postgres_image":PG,"production_changes":False,"external_effects":0}
    def check(label,f):
        nonlocal stage
        stage=label
        assert f()
        checks.append(label)
    def db(sql,role="postgres",pw=None,ok=True):
        opts=["exec","-i"];env=None
        if pw is not None:opts+=["-e","PGPASSWORD"];env={**os.environ,"PGPASSWORD":pw}
        opts += [name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U",role,"-d","postgres"]
        if pw is not None:opts+=["-h","127.0.0.1"]
        r=docker(*opts,data=sql.encode(),env=env,ok=False)
        if ok and r.returncode:
            error=r.stderr.decode(errors="replace")
            for p in (old,new,other,rolled):error=error.replace(p,"[redacted]")
            report["db_error"]=next((l[:180] for l in error.splitlines() if "ERROR:" in l or "FATAL:" in l),"unknown")
            raise RuntimeError("database statement failed")
        return r.stdout.decode().strip() if ok else r
    def login(role,pw):return db("SELECT session_user;",role,pw)
    def rejected(role,pw):
        r=db("SELECT session_user;",role,pw,ok=False)
        return r.returncode!=0 and "password authentication failed" in r.stderr.decode()
    def denied_write(role,pw):
        r=db("INSERT INTO fixture_rotation VALUES('forbidden');",role,pw,ok=False)
        return r.returncode!=0 and "permission denied" in r.stderr.decode()
    def hold(role,pw,app):
        p=subprocess.Popen(["docker","exec","-i","-e","PGPASSWORD",name,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U",role,"-d","postgres","-h","127.0.0.1"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,"PGPASSWORD":pw})
        held.append(p);p.stdin.write(("SET application_name='"+app+"'; SELECT pg_sleep(60);\n").encode());p.stdin.close()
        for _ in range(50):
            r=db("SELECT pid FROM pg_stat_activity WHERE application_name='"+app+"' AND wait_event='PgSleep';")
            if r:return p,int(r)
            time.sleep(.1)
        raise RuntimeError("held session did not start")
    try:
        docker("run","-d","--name",name,"--network","none","--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        for _ in range(50):
            if docker("exec",name,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        report["postgres_version"]=db("SHOW server_version;")
        check("private_no_network_or_published_port",lambda:json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["NetworkMode"]=="none" and not json.loads(docker("inspect",name).stdout)[0]["HostConfig"]["PortBindings"])
        stage="enforce TCP password authentication"
        docker("exec","-u","postgres",name,"sh","-c",'printf "host all all 127.0.0.1/32 scram-sha-256\n" > "$PGDATA/pg_hba.fixture"; cat "$PGDATA/pg_hba.conf" >> "$PGDATA/pg_hba.fixture"; mv "$PGDATA/pg_hba.fixture" "$PGDATA/pg_hba.conf"')
        db("SELECT pg_reload_conf();")
        time.sleep(1)
        check("explicit_tcp_scram_rule",lambda:db("SELECT auth_method FROM pg_hba_file_rules WHERE type='host' AND address='127.0.0.1' ORDER BY line_number LIMIT 1;")=="scram-sha-256")
        stage="create restricted fixture identities"
        db("SET password_encryption='scram-sha-256'; CREATE ROLE fixture_rotate LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+old+"'; CREATE ROLE fixture_other LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+other+"'; CREATE TABLE fixture_rotation(value text NOT NULL); INSERT INTO fixture_rotation VALUES('fictional-record'); REVOKE ALL ON fixture_rotation FROM PUBLIC; GRANT SELECT ON fixture_rotation TO fixture_rotate,fixture_other;")
        check("scram_password_storage",lambda:db("SELECT count(*) FROM pg_authid WHERE rolname IN ('fixture_rotate','fixture_other') AND rolpassword LIKE 'SCRAM-SHA-256$%';")=="2")
        check("old_credential_initially_accepted",lambda:login("fixture_rotate",old)=="fixture_rotate")
        check("new_credential_not_yet_accepted",lambda:rejected("fixture_rotate",new))
        check("unrelated_identity_initially_accepted",lambda:login("fixture_other",other)=="fixture_other")
        check("old_identity_read_only",lambda:db("SELECT value FROM fixture_rotation;","fixture_rotate",old)=="fictional-record" and denied_write("fixture_rotate",old))
        stage="hold authenticated sessions";p_old,pid_old=hold("fixture_rotate",old,"fixture-rotation-old");p_other,pid_other=hold("fixture_other",other,"fixture-rotation-other")
        check("both_pre_rotation_sessions_active",lambda:db("SELECT count(*) FROM pg_stat_activity WHERE pid IN ("+str(pid_old)+","+str(pid_other)+");")=="2")
        stage="rotate password";db("SET password_encryption='scram-sha-256'; ALTER ROLE fixture_rotate PASSWORD '"+new+"';")
        check("old_password_rejected_for_new_connections",lambda:rejected("fixture_rotate",old))
        check("new_password_accepted",lambda:login("fixture_rotate",new)=="fixture_rotate")
        check("existing_old_session_survives_password_change",lambda:db("SELECT count(*) FROM pg_stat_activity WHERE pid="+str(pid_old)+" AND usename='fixture_rotate';")=="1")
        stage="revoke old sessions"
        check("targeted_session_termination",lambda:db("SELECT pg_terminate_backend("+str(pid_old)+",5000);")=="t")
        check("old_session_exited",lambda:p_old.wait(timeout=10)!=0)
        check("old_pid_absent",lambda:db("SELECT count(*) FROM pg_stat_activity WHERE pid="+str(pid_old)+";")=="0")
        check("unrelated_session_still_alive",lambda:p_other.poll() is None and db("SELECT count(*) FROM pg_stat_activity WHERE pid="+str(pid_other)+" AND usename='fixture_other';")=="1")
        check("unrelated_credential_retained",lambda:login("fixture_other",other)=="fixture_other")
        check("rotated_role_still_read_only",lambda:db("SELECT value FROM fixture_rotation;","fixture_rotate",new)=="fictional-record" and denied_write("fixture_rotate",new))
        check("rotated_login_no_admin_privileges",lambda:db("SELECT NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolinherit FROM pg_roles WHERE rolname='fixture_rotate';")=="t")
        stage="rollback attempted rotation";db("BEGIN; ALTER ROLE fixture_rotate PASSWORD '"+rolled+"'; ROLLBACK;")
        check("rolled_back_candidate_rejected",lambda:rejected("fixture_rotate",rolled))
        check("current_password_remains_valid",lambda:login("fixture_rotate",new)=="fixture_rotate")
        check("original_password_stays_revoked",lambda:rejected("fixture_rotate",old))
        check("data_integrity_preserved",lambda:db("SELECT count(*)||','||min(value) FROM fixture_rotation;")=="1,fictional-record")
        assert len(checks)==22
        report.update(status="passed",passed=len(checks),expected=22,checks=checks)
    except Exception as e:report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=22,checks=checks)
    finally:
        report["cleanup_success"]=docker("rm","-f","-v",name,ok=False).returncode==0
        for p in held:
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.wait()
        report["elapsed_seconds"]=round(time.monotonic()-start,3)
        report["limitations"]="Disposable fixture users and isolated database only. No n8n credential rotation, production session inventory, vault integration, live TLS, actual secrets or security acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
