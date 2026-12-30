"""Private native owner test. Only structural diagnostics are emitted."""
import http.client
import json
import sys
import time
from http.cookies import SimpleCookie

p=json.load(sys.stdin)
checks=[];stage="REST readiness";last=None;diagnostics={}
EMAIL="owner@example.com"
def req(method,path,body=None,cookie=None):
    c=http.client.HTTPConnection(p["server"],5678,timeout=10)
    heads={"Host":"localhost","X-Forwarded-Proto":"https","X-Forwarded-Host":"localhost",
           "Accept":"application/json","Origin":"https://localhost"}
    if body is not None:heads["Content-Type"]="application/json"
    if cookie:heads["Cookie"]=cookie
    try:
        c.request(method,path,body=json.dumps(body) if body is not None else None,headers=heads)
        r=c.getresponse()
        raw=r.read(65536);ct=r.getheader("Content-Type","").lower()
        cookie_headers=[v for k,v in r.getheaders() if k.lower()=="set-cookie"]
        try: obj=json.loads(raw)
        except (ValueError,UnicodeError):obj=None
        diag={"status":r.status,"body_kind":"json" if obj is not None else ("html" if "html" in ct else "other"),
              "json_content_type":"json" in ct,"json_object":isinstance(obj,dict),
              "data_envelope":isinstance(obj,dict) and "data" in obj,"set_cookie_count":len(cookie_headers)}
        return r.status,obj,cookie_headers,diag
    finally:c.close()

def unwrap(obj):
    return obj.get("data",obj) if isinstance(obj,dict) else None

try:
    # Health alone does not establish REST controller availability.
    for _ in range(30):
        try:
            last,obj,_,d=req("GET","/rest/settings")
            diagnostics["settings"]=d
            if last==200 and d["json_content_type"] and isinstance(unwrap(obj),dict):break
        except (OSError,http.client.HTTPException):pass
        time.sleep(1)
    else:raise RuntimeError("REST settings not ready")
    checks.append("native_rest_ready_json")
    stage="bootstrap"
    last,obj,cookies,d=req("POST","/rest/owner/setup",{"email":EMAIL,"firstName":"Fixture","lastName":"Owner","password":p["password"]})
    user=unwrap(obj)
    d["expected_owner_identity"]=isinstance(user,dict) and user.get("email")==EMAIL
    diagnostics["setup"]=d
    assert last in (200,201) and d["json_content_type"] and d["expected_owner_identity"]
    checks.append("fictional_native_owner_initialized")
    stage="native explicit login"
    last,obj,cookies,d=req("POST","/rest/login",{"emailOrLdapLoginId":EMAIL,"password":p["password"]})
    user=unwrap(obj)
    d["expected_owner_identity"]=isinstance(user,dict) and user.get("email")==EMAIL
    jar=SimpleCookie()
    for header in cookies:jar.load(header)
    morsels=[v for v in jar.values() if v.key=="n8n-auth" and v["secure"] and v["httponly"]]
    d["secure_httponly_auth_cookie_present"]=bool(morsels)
    diagnostics["login"]=d
    assert last==200 and d["json_content_type"] and d["expected_owner_identity"] and morsels
    cookie="; ".join(m.key+"="+m.value for m in morsels)
    checks.append("native_session_cookie_secure_httponly")
    stage="native authorized and anonymous contrast"
    last,obj,_,d=req("GET","/rest/workflows",cookie=cookie)
    d["workflow_list_shape"]=isinstance(obj,dict) and isinstance(obj.get("data"),list)
    diagnostics["authenticated_workflows"]=d
    assert last==200 and d["json_content_type"] and d["workflow_list_shape"]
    last,obj,_,d=req("GET","/rest/workflows")
    diagnostics["anonymous_workflows"]=d
    assert last in (401,403)
    checks.append("native_session_allows_workflows_anonymous_denied")
    print(json.dumps({"status":"passed","checks":checks,"diagnostics":diagnostics}))
except Exception as e:
    print(json.dumps({"status":"failed","checks":checks,"failed_stage":stage,"last_http_status":last,"failure_type":type(e).__name__,"diagnostics":diagnostics}))
    sys.exit(1)
