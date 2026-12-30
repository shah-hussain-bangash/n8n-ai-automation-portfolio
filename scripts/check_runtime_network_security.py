"""Private disposable network/TLS lab. No external targets or production data."""
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
N8N="n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
NGINX="nginx:alpine"
EXPECTED=22

def run(args, data=None, env=None, ok=True, timeout=120):
    p=subprocess.run(args,input=data,capture_output=True,env=env,timeout=timeout)
    if ok and p.returncode: raise RuntimeError("isolated subprocess failed: "+args[0])
    return p

def docker(*args,**kw): return run(["docker",*args],**kw)
def openssl(*args,**kw): return run(["openssl",*args],**kw)
def inspect(name): return json.loads(docker("inspect",name).stdout)[0]

def main():
    started=time.monotonic()
    suffix=secrets.token_hex(5); front="n8n-sec-front-"+suffix; back="n8n-sec-back-"+suffix
    server="n8n-sec-app-"+suffix; edge="n8n-sec-edge-"+suffix
    user="fixture"; password=secrets.token_hex(24); key=secrets.token_hex(32)
    auth=user+":"+password
    checks=[]; stage="image resolution"
    report={"scope":"isolated synthetic TLS edge, n8n API access and network control lab",
            "n8n_image":N8N,"production_changes":False,"production_acceptance":False}
    try:
        digest=docker("image","inspect","--format","{{index .RepoDigests 0}}",NGINX).stdout.decode().strip()
        assert "@sha256:" in digest
        report["nginx_image"]=digest
        with tempfile.TemporaryDirectory(prefix="n8n-sec-lab-") as d:
            root=Path(d); state=root/"state"; state.mkdir(mode=0o700)
            tls=root/"tls"; tls.mkdir(); conf=root/"nginx.conf"
            keyfile=root/"n8n-key"; keyfile.write_text(key);keyfile.chmod(0o600)
            stage="ephemeral certificate and edge credential"
            openssl("req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                    "-subj","/CN=Fixture CA","-keyout",str(tls/"ca.key"),"-out",str(tls/"ca.crt"))
            openssl("req","-newkey","rsa:2048","-nodes","-subj","/CN=localhost",
                    "-keyout",str(tls/"server.key"),"-out",str(tls/"server.csr"))
            ext=tls/"extensions";ext.write_text("subjectAltName=DNS:localhost\nextendedKeyUsage=serverAuth\n")
            openssl("x509","-req","-in",str(tls/"server.csr"),"-CA",str(tls/"ca.crt"),"-CAkey",str(tls/"ca.key"),
                    "-CAcreateserial","-days","1","-extfile",str(ext),"-out",str(tls/"server.crt"))
            (tls/"ca.key").unlink(); (tls/"server.csr").unlink();ext.unlink()
            hashed=openssl("passwd","-apr1","-stdin",data=(password+"\n").encode()).stdout.decode().strip()
            ht=tls/"htpasswd";ht.write_text(user+":"+hashed+"\n");ht.chmod(0o644)
            conf.write_text((ROOT/"examples/runtime-network-security/nginx.conf.template").read_text().replace("__UPSTREAM__",server))
            stage="isolated topology"
            docker("network","create","--internal",front)
            docker("network","create","--internal",back)
            assert inspect(front)["Internal"] and inspect(back)["Internal"]
            checks.append("both_networks_internal")
            env=dict(HOME="/data",N8N_USER_FOLDER="/data",DB_TYPE="sqlite",N8N_ENCRYPTION_KEY_FILE="/run/secrets/n8n_key",
                     N8N_HOST="localhost",N8N_PORT="5678",N8N_PROTOCOL="https",N8N_WEBHOOK_URL="https://localhost/",
                     N8N_PROXY_HOPS="1",N8N_ENDPOINT_REST="rest",N8N_DISABLE_UI="false",N8N_SECURE_COOKIE="true",N8N_DIAGNOSTICS_ENABLED="false",
                     N8N_VERSION_NOTIFICATIONS_ENABLED="false",N8N_TEMPLATES_ENABLED="false",
                     N8N_COMMUNITY_PACKAGES_ENABLED="false",N8N_BLOCK_ENV_ACCESS_IN_NODE="true",
                     N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="true",N8N_RUNNERS_ENABLED="true",N8N_RUNNERS_MODE="internal",
                     NODE_FUNCTION_ALLOW_BUILTIN="",NODE_FUNCTION_ALLOW_EXTERNAL="",N8N_RUNNERS_INSECURE_MODE="false",
                     N8N_PUBLIC_API_DISABLED="true")
            ea=[x for k,v in env.items() for x in ("-e",k+"="+v)]
            docker("run","-d","--name",server,"--pull","never","--network",back,
                   "--cap-drop","ALL","--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                   "--mount",f"type=bind,source={state},target=/data",
                   "--mount",f"type=bind,source={keyfile},target=/run/secrets/n8n_key,readonly",*ea,N8N)
            app=inspect(server)
            assert set(app["NetworkSettings"]["Networks"])=={back} and not app["HostConfig"]["PortBindings"]
            checks.append("upstream_has_no_published_ports")
            assert app["HostConfig"]["CapDrop"]==["ALL"] and app["Config"]["User"] not in ("","0","root","0:0")
            checks.append("upstream_nonroot_capabilities_dropped")
            assert any(m["Destination"]=="/run/secrets/n8n_key" and not m["RW"] for m in app["Mounts"])
            assert all(key not in v for v in app["Config"]["Env"])
            assert "N8N_ENCRYPTION_KEY_FILE=/run/secrets/n8n_key" in app["Config"]["Env"]
            checks.append("encryption_key_readonly_file_not_environment_value")
            stage="native upstream health readiness"
            # This probe stays in the backend network; no external requests.
            healthcode="fetch('http://'+process.argv[1]+':5678/healthz').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(2))"
            for _ in range(35):
                probe=docker("run","--rm","--pull","never","--network",back,"--entrypoint","node",N8N,"-e",healthcode,server,ok=False,timeout=20)
                if probe.returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("upstream did not become ready")
            checks.append("native_health_on_backend")
            configs=list(state.rglob("config"))
            assert len(configs)==1 and json.loads(configs[0].read_text())["encryptionKey"]==key
            checks.append("native_key_file_loaded")
            stage="network boundary negative control"
            addr=inspect(server)["NetworkSettings"]["Networks"][back]["IPAddress"]
            # A probe on the separate front network must not reach the backend address.
            netcode="const n=require('node:net');let s=n.connect({host:process.argv[1],port:5678});s.on('connect',()=>{s.destroy();process.exit(0)});s.on('error',()=>process.exit(23));s.setTimeout(2500,()=>{s.destroy();process.exit(23)})"
            probe=docker("run","--rm","--pull","never","--network",front,"--entrypoint","node",N8N,"-e",netcode,addr,ok=False)
            assert probe.returncode==23
            checks.append("front_cannot_connect_directly_to_upstream")
            stage="TLS edge startup"
            # No host port is published; the client runs within the private front network.
            docker("run","-d","--name",edge,"--pull","never","--network",back,
                   "--security-opt","no-new-privileges",
                   "--mount",f"type=bind,source={tls},target=/lab-tls,readonly",
                   "--mount",f"type=bind,source={conf},target=/etc/nginx/nginx.conf,readonly",digest)
            docker("network","connect",front,edge)
            edgeinfo=inspect(edge); assert set(edgeinfo["NetworkSettings"]["Networks"])=={front,back}
            assert not edgeinfo["HostConfig"]["PortBindings"]
            stage="TLS private client"
            # The runner is not a member of the private front network. Probe from a
            # disposable client in that network instead of depending on host routing.
            client_digest=docker("image","inspect","--format","{{index .RepoDigests 0}}","python:3.12-alpine").stdout.decode().strip()
            assert "@sha256:" in client_digest
            report["client_image"]=client_digest
            client=ROOT/"examples/runtime-network-security/tls_client.py"
            def tls_probe(mode):
                probe=docker("run","--rm","-i","--pull","never","--network",front,
                       "--cap-drop","ALL","--security-opt","no-new-privileges",
                       "--mount",f"type=bind,source={client},target=/lab/client.py,readonly",
                       "--mount",f"type=bind,source={tls/'ca.crt'},target=/lab/ca.crt,readonly",
                       client_digest,"python","-B","/lab/client.py",
                       data=json.dumps({"edge":edge,"auth":auth,"mode":mode}).encode(),ok=False,timeout=180)
                summary=json.loads(probe.stdout)
                checks.extend(summary["checks"])
                return summary
            transport=tls_probe("transport")
            report["transport_suite"]=transport
            stage="native owner bootstrap and authenticated controls"
            client_digest=docker("image","inspect","--format","{{index .RepoDigests 0}}","python:3.12-alpine").stdout.decode().strip()
            assert "@sha256:" in client_digest
            report["client_image"]=client_digest
            # Bootstrap only this empty lab, over the private backend; no setup route on the edge.
            bootstrap=docker("run","--rm","-i","--pull","never","--network",back,
                    "--cap-drop","ALL","--security-opt","no-new-privileges",
                    "--mount",f"type=bind,source={ROOT/'examples/runtime-network-security'/'owner_client.py'},target=/lab/owner.py,readonly",
                    client_digest,"python","-B","/lab/owner.py",
                    data=json.dumps({"server":server,"password":"FixtureA1!"+secrets.token_hex(24)}).encode(),ok=False)
            owner_summary=json.loads(bootstrap.stdout)
            checks.extend(owner_summary["checks"])
            report["owner_suite"]=owner_summary
            if bootstrap.returncode or owner_summary["status"]!="passed":
                stage="owner: "+owner_summary.get("failed_stage","unknown")
                report["owner_status"]=owner_summary.get("last_http_status")
                report["owner_failure_type"]=owner_summary.get("failure_type")
                report["owner_suite"]=owner_summary
            if owner_summary["status"]=="passed":
                native_edge=tls_probe("native")
                report["native_edge_suite"]=native_edge
            else:
                report["native_edge_suite"]={"status":"not_run","reason":"owner identity not established"}
            stage="final acceptance"
            assert all(report[k]["status"]=="passed" for k in ("transport_suite","owner_suite","native_edge_suite"))
            assert len(checks)==EXPECTED
        report.update(status="passed",checks=checks,passed=len(checks),expected=EXPECTED)
    except Exception as e:
        report.update(status="failed",failed_stage=stage,failure_type=type(e).__name__,checks=checks,passed=len(checks),expected=EXPECTED)
    finally:
        cleanup=True
        for c in (edge,server):
            if docker("container","inspect",c,ok=False).returncode==0:
                cleanup=(docker("rm","-f","-v",c,ok=False).returncode==0) and cleanup
        for n in (front,back):
            if docker("network","inspect",n,ok=False).returncode==0:
                cleanup=(docker("network","rm",n,ok=False).returncode==0) and cleanup
        report["cleanup_success"]=cleanup
        report["elapsed_seconds"]=round(time.monotonic()-started,1)
        report["limitations"]="Synthetic read-only TLS lab; not production proxy, IAM/RBAC, full web editor, key vault, egress allowlist, external certificates, or remediated artifact acceptance."
        print(json.dumps(report,indent=2))
    if report["status"]!="passed" or not report["cleanup_success"]:raise SystemExit(1)

if __name__=="__main__":main()
