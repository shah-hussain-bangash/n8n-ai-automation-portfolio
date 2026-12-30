"""Encrypted physical backup and named restore point lab. No real production data."""
import json,os,secrets,subprocess,time,tempfile,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PG="postgres@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93"
JS=ROOT/"scripts/backup_envelope.js"
def run(args,data=None,env=None,ok=True,timeout=180):
    r=subprocess.run(args,input=data,capture_output=True,env=env,timeout=timeout)
    if ok and r.returncode:raise RuntimeError("isolated subprocess failed: "+args[0]+" "+args[1])
    return r
def docker(*a,**kw):return run(["docker",*a],**kw)
def main():
    name="pitr-fixture-"+secrets.token_hex(5);src=name+"-src";dst=name+"-dst"
    archive=name+"-archive";backup=name+"-backup";recovered=name+"-recovered";restored_wal=name+"-wal"
    volumes=(archive,backup,recovered,restored_wal)
    checks=[];stage="startup";start=time.monotonic()
    report={"scope":"isolated encrypted PostgreSQL physical backup and named point-in-time recovery lab","postgres_image":PG,"production_changes":False,"external_effects":0}
    key=secrets.token_hex(32)
    vault=tempfile.TemporaryDirectory(prefix='encrypted-backup-fixture-');vault_path=Path(vault.name)
    def check(label,condition):
        nonlocal stage
        stage=label
        assert condition
        checks.append(label)
    def db(server,sql,ok=True):
        r=docker("exec","-i",server,"psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","postgres","-d","postgres",data=sql.encode(),ok=False)
        if ok and r.returncode:
            report["sql_error"]=next((l[:160] for l in r.stderr.decode(errors="replace").splitlines() if "ERROR:" in l),"database error")
            raise RuntimeError("isolated database statement failed")
        return r.stdout.decode().strip() if ok else r
    def ready(server):
        for _ in range(60):
            if docker("exec",server,"pg_isready","-h","127.0.0.1","-U","postgres",ok=False).returncode==0:return
            time.sleep(1)
        raise RuntimeError("database readiness timeout")
    def envelope(mode,meta,data,k=key,ok=True):
        return run(["node",str(JS),mode,json.dumps(meta)],data=data,env={**os.environ,"FIXTURE_BACKUP_KEY":k},ok=ok)
    def pack(server,folder):return docker("exec",server,"tar","-czf","-","-C",folder,".").stdout
    def unpack(volume,data,verify=False):
        cmd="tar -xzf - -C /restore && chown -R postgres:postgres /restore && chmod 700 /restore"
        if verify:cmd+=" && pg_verifybackup /restore"
        return docker("run","--rm","-i","--pull","never","--network","none","--security-opt","no-new-privileges","--user","root","--entrypoint","sh","-v",volume+":/restore",PG,"-c",cmd,data=data)
    def isolated(server):
        c=json.loads(docker("inspect",server).stdout)[0];return c["HostConfig"]["NetworkMode"]=="none" and not c["HostConfig"]["PortBindings"]
    try:
        for v in volumes:docker("volume","create",v)
        docker("run","-d","--name",src,"--network","none","--security-opt","no-new-privileges",
               "-v",archive+":/archive","-v",backup+":/backup","-e","POSTGRES_PASSWORD",PG,
               "-c","wal_level=replica","-c","archive_mode=on","-c","archive_command=test ! -f /archive/%f && cp %p /archive/%f",
               env={**os.environ,"POSTGRES_PASSWORD":secrets.token_hex(32)})
        ready(src);docker("exec","-u","root",src,"chown","postgres:postgres","/archive","/backup")
        report["postgres_version"]=db(src,"SHOW server_version;")
        check("source_isolated",isolated(src))
        check("archive_mode_enabled",db(src,"SHOW archive_mode;")=="on")
        check("wal_level_replica",db(src,"SHOW wal_level;")=="replica")
        db(src,"CREATE TABLE fixture_state(id text PRIMARY KEY,value text NOT NULL); INSERT INTO fixture_state VALUES ('base','before-backup');")
        stage="physical base backup";backup_started=time.monotonic()
        docker("exec","-u","postgres",src,"pg_basebackup","-D","/backup/base","-Fp","-X","stream","-U","postgres","-c","fast","--manifest-checksums=SHA256")
        report["base_backup_seconds"]=round(time.monotonic()-backup_started,3)
        check("source_pg_verifybackup",docker("exec","-u","postgres",src,"pg_verifybackup","/backup/base",ok=False).returncode==0)
        check("source_backup_manifest_exists",docker("exec",src,"test","-f","/backup/base/backup_manifest",ok=False).returncode==0)
        db(src,"INSERT INTO fixture_state VALUES ('good','committed-after-backup');")
        lsn=db(src,"SELECT pg_create_restore_point('fixture_before_damage');")
        check("named_restore_point_created",bool(lsn and "/" in lsn))
        db(src,"DELETE FROM fixture_state WHERE id='base'; INSERT INTO fixture_state VALUES ('bad','committed-after-target');")
        expected_file=db(src,"SELECT pg_walfile_name(pg_current_wal_lsn());")
        db(src,"SELECT pg_switch_wal();")
        stage="wait for archived WAL"
        for _ in range(60):
            if db(src,"SELECT coalesce(last_archived_wal >= '"+expected_file+"',false) FROM pg_stat_archiver;")=="t" and docker("exec",src,"test","-s","/archive/"+expected_file,ok=False).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError("WAL archive timeout")
        check("required_wal_archived",docker("exec",src,"test","-s","/archive/"+expected_file,ok=False).returncode==0)
        check("source_post_target_state",db(src,"SELECT string_agg(id,',' ORDER BY id) FROM fixture_state;")=="bad,good")
        stage="encrypt actual physical backup and WAL"
        base_raw=pack(src,"/backup/base");wal_raw=pack(src,"/archive")
        base_meta={"backupId":"fixture-pitr-set","kind":"base","createdAt":"2026-12-30T10:00:00.000Z","keyId":"fixture-key"}
        wal_meta={**base_meta,"kind":"wal"}
        base_enc=envelope("seal",base_meta,base_raw).stdout;wal_enc=envelope("seal",wal_meta,wal_raw).stdout
        for filename,content in (("base.envelope",base_enc),("wal.envelope",wal_enc)):
            with os.fdopen(os.open(vault_path/filename,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:f.write(content)
        base_enc=(vault_path/"base.envelope").read_bytes();wal_enc=(vault_path/"wal.envelope").read_bytes()
        check("encrypted_storage_permissions_and_no_key",stat.S_IMODE(vault_path.stat().st_mode)==0o700 and all(stat.S_IMODE(p.stat().st_mode)==0o600 and key.encode() not in p.read_bytes() for p in vault_path.iterdir()))
        base_obj=json.loads(base_enc);wal_obj=json.loads(wal_enc)
        report["encrypted_base_bytes"]=len(base_enc);report["encrypted_wal_bytes"]=len(wal_enc)
        check("base_and_wal_encrypted",base_obj["bytes"]==len(base_raw) and wal_obj["bytes"]==len(wal_raw) and base_obj["nonce"]!=wal_obj["nonce"])
        check("physical_wrong_key_rejected",envelope("open",base_meta,base_enc,k=secrets.token_hex(32),ok=False).returncode!=0)
        check("physical_wrong_scope_rejected",envelope("open",wal_meta,base_enc,ok=False).returncode!=0)
        import base64
        changed=bytearray(base64.b64decode(wal_obj["ciphertext"]));changed[len(changed)//2]^=1
        tampered={**wal_obj,"ciphertext":base64.b64encode(changed).decode()}
        rejected=envelope("open",wal_meta,json.dumps(tampered).encode(),ok=False)
        check("physical_wal_tampering_rejected_no_plaintext",rejected.returncode!=0 and rejected.stdout==b"")
        good_base=envelope("open",base_meta,base_enc).stdout;good_wal=envelope("open",wal_meta,wal_enc).stdout
        check("authenticated_base_roundtrip",good_base==base_raw)
        check("authenticated_wal_roundtrip",good_wal==wal_raw)
        # Restoration uses only decrypted authenticated artifacts, not source volumes.
        stage="rehydrate authenticated artifacts";restore_start=time.monotonic()
        unpack(recovered,good_base,verify=True);unpack(restored_wal,good_wal)
        check("rehydrated_base_pg_verifybackup",True)
        docker("run","--rm","--pull","never","--network","none","--user","root","--entrypoint","sh","-v",recovered+":/restore",PG,"-c","touch /restore/recovery.signal && chown postgres:postgres /restore/recovery.signal")
        stage="start isolated PITR target"
        docker("run","-d","--name",dst,"--network","none","--security-opt","no-new-privileges",
               "-v",recovered+":/var/lib/postgresql/data","-v",restored_wal+":/restore-wal:ro",PG,
               "-c","archive_mode=off","-c","hot_standby=on","-c","restore_command=cp /restore-wal/%f %p",
               "-c","recovery_target_name=fixture_before_damage","-c","recovery_target_action=pause")
        ready(dst)
        stage="wait for named restore point"
        for _ in range(60):
            r=db(dst,"SELECT pg_get_wal_replay_pause_state();",ok=False)
            if r.returncode==0 and r.stdout.decode().strip()=="paused":break
            time.sleep(1)
        else:raise RuntimeError("recovery did not pause at target")
        report["restore_and_replay_seconds"]=round(time.monotonic()-restore_start,3)
        check("target_isolated",isolated(dst))
        check("target_in_recovery_paused",db(dst,"SELECT pg_is_in_recovery() AND pg_get_wal_replay_pause_state()='paused';")=="t")
        check("base_record_restored",db(dst,"SELECT value FROM fixture_state WHERE id='base';")=="before-backup")
        check("post_backup_pre_target_record_replayed",db(dst,"SELECT value FROM fixture_state WHERE id='good';")=="committed-after-backup")
        check("post_target_record_excluded",db(dst,"SELECT count(*) FROM fixture_state WHERE id='bad';")=="0")
        check("named_target_exact_record_set",db(dst,"SELECT string_agg(id,',' ORDER BY id) FROM fixture_state;")=="base,good")
        r=db(dst,"INSERT INTO fixture_state VALUES ('forbidden','write');",ok=False)
        check("paused_target_read_only",r.returncode!=0 and "read-only" in r.stderr.decode())
        check("source_remains_unchanged",db(src,"SELECT string_agg(id,',' ORDER BY id) FROM fixture_state;")=="bad,good")
        assert len(checks)==24
        report.update(status="passed",passed=len(checks),expected=24,checks=checks)
    except Exception as e:
        report.update(status="failed",passed=len(checks),expected=24,checks=checks,failed_stage=stage,failure_type=type(e).__name__)
        # Only category-level diagnostics; do not publish raw container logs or any secrets.
        for server in (src,dst):
            raw=docker("logs",server,ok=False)
            logs=(raw.stdout+raw.stderr).decode(errors="replace").lower()
            report[("source" if server==src else "target")+"_diagnostics"]=[k for k in ("recovery target","permission denied","fatal","wal","archive command failed","not a valid data directory","could not restore","requested wal segment","database system is ready","recovery has paused") if k in logs]
    finally:
        for server in (src,dst):docker("rm","-f","-v",server,ok=False)
        removed=[docker("volume","rm",v,ok=False).returncode==0 for v in volumes]
        vault.cleanup()
        report["cleanup_success"]=all(removed) and not vault_path.exists();report["elapsed_seconds"]=round(time.monotonic()-start,3)
        report["limitations"]="Named WAL restore point on a tiny fictional cluster; authenticated envelopes in disposable local storage, not encrypted off-site storage, production key management, retention execution, production RTO/RPO or security acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)
if __name__=="__main__":main()
