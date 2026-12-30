"""Client runs exclusively inside the lab front network; outputs no secrets."""
import base64
import http.client
import json
import socket
import ssl
import sys
import time

payload=json.load(sys.stdin)
edge=payload["edge"];auth=payload["auth"]
checks=[];stage="TLS proxy readiness";last=None

class PrivateHTTPS(http.client.HTTPSConnection):
    def connect(self):
        self.sock=self._context.wrap_socket(socket.create_connection((edge,self.port),self.timeout),server_hostname=self.host)

def request(ctx,path="/healthz",credential=None,host="localhost",method="GET"):
    c=PrivateHTTPS(host,8443,context=ctx,timeout=5);headers={}
    if credential:headers["Authorization"]="Basic "+base64.b64encode(credential.encode()).decode()
    try:
        c.request(method,path,headers=headers)
        r=c.getresponse();return r.status,r.read(65536),dict(r.getheaders())
    finally:c.close()

def refused(fn):
    try:fn()
    except (ssl.SSLError,OSError,http.client.HTTPException):return True
    return False

def main():
    global stage,last
    ctx=ssl.create_default_context(cafile="/lab/ca.crt");ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    if payload["mode"]=="native":
        stage="native authentication"
        last=request(ctx,credential=auth,path="/rest/workflows")[0]
        assert last in (401,403)
        checks.append("edge_credentials_do_not_grant_native_workflow_access")
        return
    assert payload["mode"]=="transport"
    for _ in range(20):
        try:
            last=request(ctx,credential=auth)[0]
            if last==200:break
        except (OSError,ssl.SSLError,http.client.HTTPException):pass
        time.sleep(1)
    else:raise RuntimeError("TLS proxy not ready")
    checks.append("trusted_tls_authenticated_native_health")
    stage="missing credentials"
    status,_,headers=request(ctx)
    assert status==401 and any(k.lower()=="www-authenticate" for k in headers)
    checks.append("missing_edge_credentials_denied")
    stage="invalid credentials"
    assert request(ctx,credential="fixture:wrong")[0]==401
    checks.append("invalid_edge_credentials_denied")
    stage="public API"
    assert request(ctx,credential=auth,path="/api/v1/workflows")[0]==404
    checks.append("public_api_not_routed")
    stage="unlisted route"
    assert request(ctx,credential=auth,path="/rest/settings")[0]==404
    checks.append("unlisted_route_denied")
    stage="non read method"
    assert request(ctx,credential=auth,method="POST")[0]==405
    checks.append("non_read_method_denied")
    stage="untrusted certificate"
    assert refused(lambda:request(ssl.create_default_context(),credential=auth))
    checks.append("untrusted_certificate_denied")
    stage="hostname mismatch"
    assert refused(lambda:request(ctx,credential=auth,host="wrong.invalid"))
    checks.append("hostname_mismatch_denied")
    stage="TLS modern versions"
    v12=ssl.create_default_context(cafile="/lab/ca.crt");v12.minimum_version=v12.maximum_version=ssl.TLSVersion.TLSv1_2
    assert request(v12,credential=auth)[0]==200
    v13=ssl.create_default_context(cafile="/lab/ca.crt");v13.minimum_version=v13.maximum_version=ssl.TLSVersion.TLSv1_3
    assert request(v13,credential=auth)[0]==200
    checks.append("tls_1_2_and_1_3_supported")
    stage="legacy TLS"
    legacy=ssl.create_default_context(cafile="/lab/ca.crt")
    legacy.minimum_version=legacy.maximum_version=ssl.TLSVersion.TLSv1_1
    legacy.set_ciphers("ALL:@SECLEVEL=0")
    assert refused(lambda:request(legacy,credential=auth))
    checks.append("tls_1_1_rejected")

try:
    main();print(json.dumps({"status":"passed","checks":checks}))
except Exception as e:
    print(json.dumps({"status":"failed","failed_stage":stage,"failure_type":type(e).__name__,"last_http_status":last,"checks":checks}))
    sys.exit(1)
