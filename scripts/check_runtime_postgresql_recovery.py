"""Disposable PostgreSQL disaster-recovery lab. All credentials are randomly generated fiction."""
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
import time
from pathlib import Path
from check_raw_report_runtime import ROOT, SOURCE, TERMINAL, prepare, field
from check_reliability_runtime import read_result, assert_safe, round_trip_config

BASE = "n8nio/n8n@sha256:ef1beab04097e3200cc9a595b23ae98aa8922da6b1ee63908482eaae139ab0df"
CANDIDATE = "n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
PG = "postgres:16-alpine"
APP = "fixture_app"
DB = "fixture"
CRED_ID = "FixtureAuth00001"
CRED_NAME = "Fictional recovery credential"

def run(args, env=None, data=None, allow_failure=False, timeout=180):
    out = subprocess.run(args, input=data, capture_output=True, env=env, timeout=timeout)
    if out.returncode and not allow_failure:
        # Avoid emitting command arguments, environment, SQL, output, or credentials.
        raise RuntimeError("isolated subprocess failed: " + args[1])
    return out

def docker(*args, **kwargs):
    return run(["docker", *args], **kwargs)

def psql(container, sql, db="postgres"):
    return docker("exec","-i",container,"psql","-X","-v","ON_ERROR_STOP=1","-At",
                  "-U","postgres","-d",db,data=sql.encode()).stdout.decode().strip()

def init_pg(container, network, password, app_password, image):
    docker("run","-d","--name",container,"--network",network,
           "--security-opt","no-new-privileges","-e","POSTGRES_PASSWORD",image,
           env={**os.environ,"POSTGRES_PASSWORD":password})
    for _ in range(60):
        if docker("exec",container,"pg_isready","-U","postgres","-d","postgres",allow_failure=True).returncode==0:
            # TCP readiness avoids the temporary Unix-only init server.
            if docker("exec",container,"pg_isready","-h","127.0.0.1","-U","postgres","-d","postgres",allow_failure=True).returncode==0:
                break
        time.sleep(1)
    else: raise RuntimeError("PostgreSQL readiness timeout")
    psql(container, f"CREATE ROLE {APP} LOGIN PASSWORD '{app_password}' NOSUPERUSER NOCREATEDB NOCREATEROLE;")
    assert psql(container,f"SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname='{APP}';") == "f"
    psql(container,f"CREATE DATABASE {DB} OWNER {APP};")

def cli(folder, image, server, network, password, key, *args, allow_failure=False, database=DB):
    vals = dict(HOME="/data",N8N_USER_FOLDER="/data",DB_TYPE="postgresdb",
                DB_POSTGRESDB_HOST=server,DB_POSTGRESDB_PORT="5432",DB_POSTGRESDB_DATABASE=database,
                DB_POSTGRESDB_USER=APP,DB_POSTGRESDB_PASSWORD=password,N8N_ENCRYPTION_KEY=key,
                N8N_DIAGNOSTICS_ENABLED="false",N8N_VERSION_NOTIFICATIONS_ENABLED="false",
                N8N_TEMPLATES_ENABLED="false",N8N_LOG_LEVEL="info",N8N_RUNNERS_ENABLED="true",
                N8N_RUNNERS_MODE="internal",NODE_FUNCTION_ALLOW_BUILTIN="",NODE_FUNCTION_ALLOW_EXTERNAL="",
                N8N_RUNNERS_INSECURE_MODE="false",N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true",
                N8N_COMMUNITY_PACKAGES_ENABLED="false")
    envargs=[a for k in vals for a in ("-e",k)]
    return docker("run","--rm","--pull","never","--network",network,"--cap-drop","ALL",
                  "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                  "--mount",f"type=bind,source={folder},target=/data",*envargs,image,*args,
                  env={**os.environ,**vals},allow_failure=allow_failure)

def verify(folder,image,server,network,pw,key,version,wf,expected,secret,database=DB):
    def call(*args): return cli(folder,image,server,network,pw,key,*args,database=database)
    assert call("--version").stdout.decode().strip().splitlines()[-1]==version
    call("export:workflow","--all","--output=/data/workflows.json")
    exports=json.loads((folder/"workflows.json").read_text())
    assert len(exports)==1
    out=exports[0]
    assert_safe(out)
    assert out["name"]==wf["name"] and out["connections"]==wf["connections"]
    assert round_trip_config(out)==round_trip_config(wf)
    call("export:credentials","--all","--output=/data/encrypted.json")
    creds=json.loads((folder/"encrypted.json").read_text())
    assert len(creds)==1 and creds[0]["id"]==CRED_ID and creds[0]["name"]==CRED_NAME
    assert creds[0]["type"]=="httpBasicAuth" and isinstance(creds[0]["data"],str)
    assert all(v not in creds[0]["data"] for v in secret.values())
    ciphertext=creds[0]["data"]
    assert psql(server,"SELECT data FROM credentials_entity WHERE id='"+CRED_ID+"';",database)==ciphertext
    call("export:credentials","--all","--decrypted","--output=/data/decrypted.json")
    f=folder/"decrypted.json"
    try:
        recovered=json.loads(f.read_text())
        assert len(recovered)==1 and recovered[0]["id"]==CRED_ID and recovered[0]["data"]==secret
    finally:
        f.unlink(missing_ok=True)
    result=read_result(call("execute","--id="+out["id"],"--rawOutput").stdout.decode())
    assert result and not result.get("error") and result["lastNodeExecuted"]==TERMINAL
    assert set(result["runData"])=={n["name"] for n in wf["nodes"]}
    report=result["runData"][TERMINAL][-1]["data"]["main"][0][0]["json"]
    for k,v in expected.items(): assert field(report,k)==v
    return ciphertext,{k:field(report,k) for k in expected}

def restore(container, archive, database):
    # Database roles are deliberately provisioned independently; no source cluster globals imported.
    docker("exec","-i",container,"pg_restore","-U","postgres","--role="+APP,
           "--dbname="+database,"--no-owner","--no-privileges","--exit-on-error",
           "--single-transaction",data=archive)

def main():
    name="n8n-pg-fixture-"+secrets.token_hex(5)
    network=name+"-net"; source=name+"-src"; recovered=name+"-restore"
    app_pw=secrets.token_hex(32); admin_pw=secrets.token_hex(32); key=secrets.token_hex(32)
    secret={"user":"fixture-"+secrets.token_hex(16),"password":secrets.token_hex(32)}
    raw=(ROOT/SOURCE).read_bytes()
    _,wf,expected=prepare(json.loads(raw))[0]
    checks=[]; stage="pull identity"; started=time.monotonic()
    result={"scope":"isolated official n8n and PostgreSQL fixture disaster recovery",
            "baseline":BASE,"candidate":CANDIDATE,"workflow_sha256":hashlib.sha256(raw).hexdigest(),
            "production_changes":False,"production_acceptance":False}
    os.umask(0o077)
    try:
        pg_id=docker("image","inspect","--format","{{index .RepoDigests 0}}",PG).stdout.decode().strip()
        assert "@sha256:" in pg_id
        result["postgres_image"]=pg_id
        stage="private network"
        docker("network","create","--internal",network)
        assert docker("network","inspect","--format","{{.Internal}}",network).stdout.decode().strip()=="true"
        checks.append("internal_network")
        stage="fresh source and recovery postgres"
        init_pg(source,network,admin_pw,app_pw,pg_id)
        init_pg(recovered,network,admin_pw,app_pw,pg_id)
        result["postgres_version"]=psql(source,"SHOW server_version;")
        assert psql(recovered,"SHOW server_version;")==result["postgres_version"]
        checks.append("independent_postgres_instances_non_superuser_app")
        with tempfile.TemporaryDirectory(prefix="n8n-postgres-fixture-") as d:
            root=Path(d)
            src=root/"source"; src.mkdir()
            (src/"imports").mkdir()
            (src/"imports"/"workflow.json").write_text(json.dumps(wf))
            (src/"credentials.json").write_text(json.dumps([{"id":CRED_ID,"name":CRED_NAME,
                  "type":"httpBasicAuth","data":secret}]))
            stage="baseline import"
            cli(src,BASE,source,network,app_pw,key,"import:workflow","--separate","--input=/data/imports")
            cli(src,BASE,source,network,app_pw,key,"import:credentials","--input=/data/credentials.json")
            (src/"credentials.json").unlink()
            stage="baseline verification"
            cipher,before=verify(src,BASE,source,network,app_pw,key,"2.50.6",wf,expected,secret)
            checks.extend(["baseline_inactive_workflow_and_output","baseline_encrypted_credential_and_decryption"])
            stage="offline backup"
            # No n8n process is running; pg_dump produces a consistent custom-format database archive.
            archive=docker("exec",source,"pg_dump","-U","postgres","-d",DB,"--format=custom","--no-owner","--no-privileges").stdout
            assert archive.startswith(b"PGDMP") and len(archive)>1024
            archive_hash=hashlib.sha256(archive).hexdigest()
            assert all(v.encode() not in archive for v in secret.values())
            checks.append("custom_format_database_backup")
            stage="corrupt archive negative control"
            rejected=docker("exec","-i",recovered,"pg_restore","--list",data=archive[:4],allow_failure=True)
            assert rejected.returncode!=0
            checks.append("truncated_archive_rejected")
            stage="restore into independent postgres"
            assert psql(recovered,"SELECT count(*) FROM information_schema.tables WHERE table_schema='public';",DB)=="0"
            restore(recovered,archive,DB)
            assert psql(recovered,"SELECT count(*) FROM credentials_entity;",DB)=="1"
            assert psql(recovered,"SELECT count(*) FROM workflow_entity;",DB)=="1"
            assert psql(recovered,"SELECT data FROM credentials_entity WHERE id='"+CRED_ID+"';",DB)==cipher
            checks.extend(["clean_independent_database_restore","restored_encrypted_row_matches"])
            stage="correct key restore"
            dst=root/"restored"; dst.mkdir()
            recovered_cipher,after=verify(dst,BASE,recovered,network,app_pw,key,"2.50.6",wf,expected,secret)
            assert recovered_cipher==cipher and after==before
            checks.extend(["restored_original_key_decrypts","restored_baseline_workflow_matches"])
            stage="wrong key negative control on independent clone"
            psql(recovered,f"CREATE DATABASE wrongkey OWNER {APP};")
            restore(recovered,archive,"wrongkey")
            wrong=root/"wrong";wrong.mkdir()
            out=cli(wrong,BASE,recovered,network,app_pw,secrets.token_hex(32),"export:credentials","--all",
                    "--decrypted","--output=/data/negative.json",allow_failure=True,database="wrongkey")
            negative=wrong/"negative.json"
            # Some CLI commands may log errors without nonzero exit; require absence of any decrypted export.
            assert not negative.exists()
            assert all(v.encode() not in out.stdout and v.encode() not in out.stderr for v in secret.values())
            checks.append("wrong_key_cannot_export_plaintext")
            stage="candidate forward migration on separate clone"
            psql(recovered,f"CREATE DATABASE forward OWNER {APP};")
            restore(recovered,archive,"forward")
            fwd=root/"forward"; fwd.mkdir()
            _,forward_report=verify(fwd,CANDIDATE,recovered,network,app_pw,key,"3.7.7",wf,expected,secret,database="forward")
            assert forward_report==before
            checks.extend(["candidate_forward_workflow_matches","candidate_forward_credential_decrypts"])
            stage="post migration original isolation"
            assert psql(source,"SELECT data FROM credentials_entity WHERE id='"+CRED_ID+"';",DB)==cipher
            assert psql(recovered,"SELECT data FROM credentials_entity WHERE id='"+CRED_ID+"';",DB)==cipher
            assert hashlib.sha256(archive).hexdigest()==archive_hash
            checks.append("source_and_clean_restore_unchanged")
        result.update(status="passed",checks=checks,passed=len(checks),expected=14,
                      terminal_assertions_total=3*len(expected),terminal_assertions_per_execution=len(expected))
        assert len(checks)==14
    except Exception as e:
        result.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,checks=checks,passed=len(checks),expected=14)
    finally:
        # No DB dump, encryption key, plaintext export, environment, or raw subprocess output is archived.
        cleanup=True
        for container in (source,recovered):
            existing=docker("container","inspect",container,allow_failure=True)
            if existing.returncode==0:
                cleanup=cleanup and docker("rm","-f","-v",container,allow_failure=True).returncode==0
        exists=docker("network","inspect",network,allow_failure=True)
        if exists.returncode==0:
            cleanup=cleanup and docker("network","rm",network,allow_failure=True).returncode==0
        result["cleanup_success"]=cleanup
        result["elapsed_seconds"]=round(time.monotonic()-started,1)
        result["limitations"]="Synthetic lab only; no production credentials, TLS, PITR, real RTO/RPO, connected providers, or restricted image tested."
        print(json.dumps(result,indent=2))
    if result["status"]!="passed" or not result["cleanup_success"]: raise SystemExit(1)

if __name__=="__main__": main()
