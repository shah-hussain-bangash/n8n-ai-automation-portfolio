"""Native n8n credential rotation rehearsal using fictional credentials only."""
import json, os, secrets, shutil, sqlite3, subprocess, tempfile, time
from pathlib import Path
from check_reliability_runtime import read_result, round_trip_config
from check_runtime_retry_queue_native import PG, N8N, BASELINE, ENV

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"examples/runtime-native-credential-rotation"
SCOPE="native n8n credential replacement and revoked PostgreSQL authentication fixture"
ROLES=("fixture_rotate","fixture_other")
IDS=("RotateCred000001","OtherCred0000001")
NAMES=("Fixture rotated","Fixture unrelated")

def docker(*args, data=None, env=None, ok=True):
    r=subprocess.run(["docker",*args],input=data,capture_output=True,env=env,timeout=180)
    if ok and r.returncode: raise RuntimeError("isolated subprocess failed")
    return r

def main():
    os.umask(0o077)
    tag="native-rotation-"+secrets.token_hex(5); net=tag+"-net"; server=tag+"-pg"
    old,new,other,key,adminpw=[secrets.token_hex(32) for _ in range(5)]
    passwords=(old,new,other,key,adminpw)
    checks=[]; executions=[]; stage="startup"; start=time.monotonic()
    report={"scope":SCOPE,"baseline_image":BASELINE,"candidate_image":N8N,"postgres_image":PG,
            "production_changes":False,"external_effects":0}
    def check(label,fn):
        nonlocal stage
        stage=label
        assert fn()
        checks.append(label)
    def admin(sql,ok=True):
        r=docker("exec","-i",server,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=sql.encode(),ok=False)
        if ok and r.returncode: raise RuntimeError("database admin statement failed")
        return r.stdout.decode().strip() if ok else r
    def cli(folder,*args,image=BASELINE,ok=True):
        vals={**ENV,"N8N_ENCRYPTION_KEY":key}
        ea=[v for k in vals for v in ("-e",k)]
        r=docker("run","--rm","--pull","never","--network",net,"--cap-drop","ALL",
                 "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                 "--mount",f"type=bind,source={folder},target=/data",*ea,image,*args,
                 env={**os.environ,**vals},ok=False)
        if ok and r.returncode:
            report["failed_cli_command"]=args[0];report["cli_code"]=r.returncode
            raise RuntimeError("CLI failure")
        return r
    def cred(i,pw):
        return {"id":IDS[i],"name":NAMES[i],"type":"postgres","data":{
            "host":server,"port":5432,"database":"postgres","user":ROLES[i],"password":pw,
            "ssl":"disable","allowUnauthorizedCerts":False,"maxConnections":1}}
    def put(folder,creds):
        f=folder/"creds.json"
        try:
            f.write_text(json.dumps(creds));f.chmod(0o600)
            cli(folder,"import:credentials","--input=/data/creds.json")
        finally: f.unlink(missing_ok=True)
    def credentials(folder,image=BASELINE):
        f=folder/"encrypted.json"
        try:
            cli(folder,"export:credentials","--all","--output=/data/encrypted.json",image=image)
            rows=json.loads(f.read_text())
            assert len(rows)==2
            result={c["id"]:c["data"] for c in rows}
            assert set(result)==set(IDS) and all(isinstance(v,str) and v for v in result.values())
            assert not any(p in v for v in result.values() for p in passwords)
            return result
        finally: f.unlink(missing_ok=True)
    def decrypted(folder,expected,image=BASELINE):
        f=folder/"decrypted.json"
        try:
            cli(folder,"export:credentials","--all","--decrypted","--output=/data/decrypted.json",image=image)
            output=json.loads(f.read_text())
            return len(output)==2 and {c["id"]:c["data"] for c in output}=={c["id"]:c["data"] for c in expected}
        finally:f.unlink(missing_ok=True)
    workflows=[json.loads((DIR/f).read_text()) for f in ("rotate.json","unrelated.json")]
    def exported(folder,image=BASELINE):
        f=folder/"exported.json"
        try:
            cli(folder,"export:workflow","--all","--output=/data/exported.json",image=image)
            rows=json.loads(f.read_text())
            assert len(rows)==2
            byid={w["id"]:w for w in rows}
            for w in workflows:
                a=byid[w["id"]]
                assert not a["active"] and not a.get("pinData")
                assert round_trip_config(a)==round_trip_config(w) and a["connections"]==w["connections"]
                assert a["nodes"][-1]["credentials"]==w["nodes"][-1]["credentials"]
            return True
        finally:f.unlink(missing_ok=True)
    def execute(folder,i,image=BASELINE,denied=False):
        r=cli(folder,"execute","--id="+workflows[i]["id"],"--rawOutput",image=image,ok=False)
        combined=(r.stdout+r.stderr).decode(errors="replace")
        assert not any(p in combined for p in passwords)
        if denied:
            # Require an authentication-specific failure, never a generic error or successful row.
            assert "password authentication failed" in combined.lower()
            try: result=read_result(r.stdout.decode())
            except (ValueError,KeyError): result=None
            assert (r.returncode!=0 or (result and result.get("error")))
            if result:
                terminal=result.get("runData",{}).get("Read fictional record",[])
                assert not any(x.get("data",{}).get("main") for x in terminal)
        else:
            assert r.returncode==0
            result=read_result(r.stdout.decode())
            assert result and not result.get("error") and result["lastNodeExecuted"]=="Read fictional record"
            output=result["runData"]["Read fictional record"][-1]["data"]["main"][0]
            assert [x["json"] for x in output]==[{"identity":ROLES[i],"value":"fictional-record"}]
        executions.append({"runtime":"2.50.6" if image==BASELINE else "3.7.7","identity":ROLES[i],"outcome":"authentication_rejected" if denied else "fictional_record_read"})
        return True
    def permission_denied(role):
        r=admin("SET ROLE "+role+"; INSERT INTO fixture_rotation VALUES('forbidden');",ok=False)
        return r.returncode!=0 and b"permission denied" in r.stderr
    try:
        docker("network","create","--internal",net)
        check("internal_network",lambda:docker("network","inspect","--format","{{.Internal}}",net).stdout.decode().strip()=="true")
        docker("run","-d","--name",server,"--network",net,"--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",PG,env={**os.environ,"POSTGRES_PASSWORD":adminpw})
        for _ in range(60):
            if docker("exec",server,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("database readiness timeout")
        report["postgres_version"]=admin("SHOW server_version;")
        check("no_published_database_port",lambda:not json.loads(docker("inspect",server).stdout)[0]["HostConfig"]["PortBindings"])
        stage="explicit SCRAM rule"
        docker("exec","-u","postgres",server,"sh","-c",'printf "host all all all scram-sha-256\\n" > "$PGDATA/pg_hba.fixture"; cat "$PGDATA/pg_hba.conf" >> "$PGDATA/pg_hba.fixture"; mv "$PGDATA/pg_hba.fixture" "$PGDATA/pg_hba.conf"')
        admin("SELECT pg_reload_conf();");time.sleep(1)
        check("explicit_first_scram_host_rule",lambda:admin("SELECT auth_method FROM pg_hba_file_rules WHERE type='host' ORDER BY line_number LIMIT 1;")=="scram-sha-256")
        stage="create restricted fictional identities"
        admin("SET password_encryption='scram-sha-256'; CREATE ROLE fixture_rotate LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+old+"'; CREATE ROLE fixture_other LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOINHERIT PASSWORD '"+other+"'; CREATE TABLE fixture_rotation(value text NOT NULL); INSERT INTO fixture_rotation VALUES('fictional-record'); REVOKE ALL ON fixture_rotation FROM PUBLIC; GRANT SELECT ON fixture_rotation TO fixture_rotate,fixture_other;")
        check("both_roles_restricted",lambda:admin("SELECT count(*) FROM pg_roles WHERE rolname IN ('fixture_rotate','fixture_other') AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolinherit;")=="2")
        check("both_roles_cannot_write",lambda:all(permission_denied(r) for r in ROLES))
        with tempfile.TemporaryDirectory(prefix="native-rotation-") as d:
            root=Path(d);folder=root/"live";folder.mkdir();imports=folder/"imports";imports.mkdir()
            check("baseline_version",lambda:cli(folder,"--version").stdout.decode().strip().splitlines()[-1]=="2.50.6")
            stage="initial fixture credential import"
            put(folder,[cred(0,old),cred(1,other)])
            for i,w in enumerate(workflows):(imports/f"{i}.json").write_text(json.dumps(w))
            cli(folder,"import:workflow","--separate","--input=/data/imports")
            check("inactive_workflow_refs_before_rotation",lambda:exported(folder))
            before=credentials(folder)
            check("encrypted_credential_exports_before_rotation",lambda:len(before)==2)
            check("old_and_unrelated_decrypt_before",lambda:decrypted(folder,[cred(0,old),cred(1,other)]))
            check("old_connected_workflow_initially_succeeds",lambda:execute(folder,0))
            check("unrelated_workflow_initially_succeeds",lambda:execute(folder,1))
            stage="freeze old isolated state";stale=root/"stale";shutil.copytree(folder,stale)
            stage="rotate provider password"
            admin("SET password_encryption='scram-sha-256'; ALTER ROLE fixture_rotate PASSWORD '"+new+"';")
            check("old_connected_workflow_now_rejected",lambda:execute(folder,0,denied=True))
            check("unrelated_workflow_during_rotation_succeeds",lambda:execute(folder,1))
            stage="replace same credential ID through native CLI"
            put(folder,[cred(0,new)])
            after=credentials(folder)
            check("same_credential_ids_rotated_cipher_changed",lambda:set(after)==set(before) and after[IDS[0]]!=before[IDS[0]])
            check("unrelated_encrypted_credential_unchanged",lambda:after[IDS[1]]==before[IDS[1]])
            check("new_and_unrelated_decrypt_after",lambda:decrypted(folder,[cred(0,new),cred(1,other)]))
            check("workflow_ids_and_refs_unchanged",lambda:exported(folder))
            check("replacement_connected_workflow_succeeds",lambda:execute(folder,0))
            check("unrelated_workflow_after_replacement_succeeds",lambda:execute(folder,1))
            check("frozen_old_state_still_rejected",lambda:execute(stale,0,denied=True))
            check("candidate_version",lambda:cli(folder,"--version",image=N8N).stdout.decode().strip().splitlines()[-1]=="3.7.7")
            check("candidate_forward_inactive_workflow_refs",lambda:exported(folder,N8N))
            check("candidate_forward_credential_decryption",lambda:decrypted(folder,[cred(0,new),cred(1,other)],N8N))
            check("candidate_replacement_connected_workflow_succeeds",lambda:execute(folder,0,N8N))
            check("candidate_unrelated_workflow_succeeds",lambda:execute(folder,1,N8N))
            check("candidate_stale_state_rejected",lambda:execute(stale,0,N8N,denied=True))
            check("candidate_stale_unrelated_workflow_succeeds",lambda:execute(stale,1,N8N))
            check("no_plaintext_in_exported_workflow_or_credential_files",lambda:not any(p.encode() in f.read_bytes() for f in root.rglob("*.json") for p in passwords if f.is_file()))
        check("rotated_identity_still_read_only",lambda:permission_denied(ROLES[0]))
        check("exact_fixture_record_unchanged",lambda:admin("SELECT count(*)||','||min(value) FROM fixture_rotation;")=="1,fictional-record")
        report.update(status="passed",passed=len(checks),expected=30,checks=checks,executions=executions)
        assert len(checks)==30 and len(executions)==11
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,passed=len(checks),expected=30,checks=checks,executions=executions)
    finally:
        cleanup=docker("rm","-f","-v",server,ok=False).returncode==0
        cleanup=(docker("network","rm",net,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup;report["elapsed_seconds"]=round(time.monotonic()-start,1)
        report["limitations"]="Manual CLI fixture rotation on n8n 2.50.6, forward execution on 3.7.7. No live secrets, connected production providers, vault, active workflow sessions, TLS, production acceptance or fresh security scan."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
