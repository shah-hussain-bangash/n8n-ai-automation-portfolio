"""Initialize and test a fictional owner only on the disposable backend network."""
import http.client
import json
import sys
from http.cookies import SimpleCookie

p=json.load(sys.stdin)
checks=[];stage="bootstrap";last=None
def req(method,path,body=None,cookie=None):
    c=http.client.HTTPConnection(p["server"],5678,timeout=15)
    heads={"Host":"localhost","X-Forwarded-Proto":"https","X-Forwarded-Host":"localhost"}
    if body is not None:heads["Content-Type"]="application/json"
    if cookie:heads["Cookie"]=cookie
    try:
        c.request(method,path,body=json.dumps(body) if body is not None else None,headers=heads)
        r=c.getresponse()
        return r.status,r.read(65536),r.getheader("Set-Cookie"),r.getheader("Content-Type","")
    finally:c.close()

try:
    last,body,setcookie,ctype=req("POST","/rest/owner/setup",{"email":"owner@example.invalid","firstName":"Fixture","lastName":"Owner","password":p["password"]})
    assert last in (200,201) and "json" in ctype.lower() and setcookie
    assert isinstance(json.loads(body),dict)
    checks.append("fictional_native_owner_initialized")
    stage="session cookie"
    cookies=SimpleCookie();cookies.load(setcookie)
    assert cookies
    # Native session cookies should be marked Secure and HttpOnly.
    morsels=[v for v in cookies.values() if v["secure"] and v["httponly"]]
    assert morsels
    cookie="; ".join(m.key+"="+m.value for m in morsels)
    checks.append("native_session_cookie_secure_httponly")
    stage="native authorized and unauthenticated contrast"
    last,body,_,ctype=req("GET","/rest/workflows",cookie=cookie)
    assert last==200 and "json" in ctype.lower()
    data=json.loads(body)
    assert isinstance(data,dict) and isinstance(data.get("data"),list)
    last,_,_,_=req("GET","/rest/workflows")
    assert last in (401,403)
    checks.append("native_session_allows_workflows_anonymous_denied")
    print(json.dumps({"status":"passed","checks":checks}))
except Exception as e:
    print(json.dumps({"status":"failed","checks":checks,"failed_stage":stage,"last_http_status":last,"failure_type":type(e).__name__}))
    sys.exit(1)
